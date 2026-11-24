import os
import uuid
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from agent import agentConfig
from agent.usageBudget import UsageBudget
from database.databaseManager import agentEngine
from dependencies import buildLookupTools, buildRecommendationService
from services.agentService import AgentJob, AgentService
from tests.fakeData import endTestTransaction, startTestTransaction

# The cases of tests/agent/agent_recommendation_test_case.md, run with the real model.
# Run on purpose only (local is free, openai costs about $0.001 a case):
#   ../.venv/bin/python -m pytest -m agent tests/agent/testAgentRecommendations.py -s
#   AGENT_TEST_PROVIDER=openai ../.venv/bin/python -m pytest -m agent tests/agent/testAgentRecommendations.py -s
# The tools read the course data, the draft and its audit row are saved in a transaction that is rolled back.
# Every run writes a report to tests/agent/results/<dd_mm_yy>/agentRecommendations_<provider>_<time>.md (gitignored)

pytestmark = pytest.mark.agent

PROVIDER = os.getenv("AGENT_TEST_PROVIDER", "local")
RESULTS_DIR = Path(__file__).parent / "results"

# (case, complaint, expected top doc, fact id that must be in factsUsed,
#  needsHumanApproval expected or None = not scored, words the text must contain)
TEST_CASES = [
    ("AGT-01", "CMP001", "KB-003", "FEE001", True, []),
    ("AGT-02", "CMP014", "KB-004", "CMP014", None, []),
    ("AGT-03", "CMP009", "KB-002", "CMP009", True, ["fraud specialist"]),
]


@pytest.fixture(scope="module")
def agentService():
    # one service for every case, so the policy search loads its models once
    return AgentService(openToolSession=lambda: Session(agentEngine),
                        openAppSession=None,
                        buildTools=buildLookupTools,
                        buildRecommendationService=buildRecommendationService,
                        budget=UsageBudget(agentConfig.OPENAI_USAGE_FILE, agentConfig.DAILY_OPENAI_BUDGET_USD))


@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    yield session
    endTestTransaction(connection, outerTransaction, session)


# collects one result per case, then writes the report once all the cases ran
@pytest.fixture(scope="module")
def results():
    results = []
    yield results
    if results:
        writeReport(results)


def bestRank(run, expectedSource):
    # the best position of a chunk of the expected policy in any search of the run, None if never returned
    ranks = []
    for step in run.trace:
        for rank, chunkId in enumerate(step.chunkIds or [], start=1):
            if run.chunksSeen[chunkId].sourceId == expectedSource:
                ranks.append(rank)
    return min(ranks) if ranks else None


@pytest.mark.parametrize("case, complaintId, expectedSource, expectedFact, expectedApproval, expectedWords",
                         TEST_CASES)
def testAgentRecommendation(agentService, dbSession, results, case, complaintId, expectedSource, expectedFact,
                            expectedApproval, expectedWords):
    agentService.openAppSession = lambda: dbSession
    job = AgentJob(jobId=str(uuid.uuid4()), complaintId=complaintId, analystId="EMP001", provider=PROVIDER)
    # runs in this thread, the queue isn't needed here
    agentService.runJob(job)

    run = job.run
    draft = run.draft
    rank = bestRank(run, expectedSource)
    citedSources = sorted({chunk.sourceId for chunk in run.citedChunks()})
    checks = {"Done": job.status == "done",
              "Policy retrieved": rank is not None,
              "Policy cited": expectedSource in citedSources}
    if draft is not None:
        checks["Fact used"] = any(expectedFact in fact for fact in draft.factsUsed)
        if expectedApproval is not None:
            checks["Approval"] = draft.needsHumanApproval == expectedApproval
        for word in expectedWords:
            checks[f'Words "{word}"'] = word.lower() in draft.recommendationText.lower()

    results.append({"case": case, "complaintId": complaintId, "expected": expectedSource, "rank": rank,
                     "citedSources": citedSources, "checks": checks, "job": job})

    failed = [name for name, passed in checks.items() if not passed]
    assert not failed, f"{case} failed: {', '.join(failed)}. {job.error or ''}"


def writeReport(results):
    now = datetime.now()
    folder = RESULTS_DIR / now.strftime("%d_%m_%y")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"agentRecommendations_{PROVIDER}_{now.strftime('%H%M%S')}.md"

    passedCases = sum(all(result["checks"].values()) for result in results)
    lines = [f"# Agent recommendation tests - {now.strftime('%Y-%m-%d %H:%M')}", "",
             f"Provider: {PROVIDER} ({agentConfig.PROVIDER_MODELS[PROVIDER]}). "
             f"Cases from tests/agent/agent_recommendation_test_case.md.", "",
             f"**{passedCases}/{len(results)} cases passed**", "",
             "| Case | Complaint | Expected doc | Best rank | Cited docs | Failed checks | Calls | Tokens in/out | USD |",
             "|---|---|---|---|---|---|---|---|---|"]
    for result in results:
        run = result["job"].run
        failed = [name for name, passed in result["checks"].items() if not passed] or ["none"]
        lines.append(f"| {result['case']} | {result['complaintId']} | {result['expected']} | {result['rank'] or '-'} "
                     f"| {', '.join(result['citedSources']) or '-'} | {', '.join(failed)} | {run.modelCalls} "
                     f"| {run.inputTokens}/{run.outputTokens} | {run.costUsd:.5f} |")

    for result in results:
        job = result["job"]
        run = job.run
        lines += ["", f"## {result['case']} - {result['complaintId']}", ""]
        lines += [f"- {name}: {'PASS' if passed else 'FAIL'}" for name, passed in result["checks"].items()]
        if job.error:
            lines.append(f"- Error: {job.error}")
        lines += ["", "Trace:", ""]
        for step in run.trace:
            extra = f" -> chunks {', '.join(f'{chunkId} ({run.chunksSeen[chunkId].sourceId})' for chunkId in step.chunkIds)}" \
                if step.chunkIds else ""
            arguments = "" if step.tool == "submitRecommendation" else f" {step.input}"
            lines.append(f"{step.step}. {step.tool}{arguments} ({step.seconds}s){' ' + step.error if step.error else ''}{extra}")
        if run.draft is not None:
            draft = run.draft
            lines += ["", "Draft:", "", f"> {draft.recommendationText}", "",
                      f"- Facts used: {'; '.join(draft.factsUsed)}",
                      f"- Cited chunks: {', '.join(draft.citedChunkIds) or 'none'}",
                      f"- Needs human approval: {draft.needsHumanApproval}",
                      f"- Confidence: {draft.confidenceScore}"]
    path.write_text("\n".join(lines) + "\n")
    print(f"\nreport written to {path}")
