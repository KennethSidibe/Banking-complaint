import os
from collections import Counter
from datetime import datetime
from pathlib import Path

import pytest

from RAG.chromaStore import get_chroma_client
from RAG.config import CONFIG
from RAG.contextBuilder import ContextBuilder
from RAG.policyChunker import PyDocxChunker

# checks that the right policy is in the 5 chunks sent to the LLM, it stops before the LLM
# run from app/ with: ../.venv/bin/python -m pytest -m rag tests/rag/testRetrieval.py
# every run writes a report to tests/rag/results/<dd_mm_yy>/<id>/<id>_test.md (gitignored)
pytestmark = pytest.mark.rag

# openai only, so this never calls ollama
if CONFIG.provider != "openai":
    pytest.skip("retrieval tests run with PROVIDER = 'openai' only", allow_module_level=True)

RESULTS_DIR = Path(__file__).parent / "results"
TOP_N = 5
CACHE_PATH = os.path.join(CONFIG.chunks_dir, "chunks_docx.json")
# checked before any test runs, so the report can say if the chunks came from the cache
CACHE_EXISTED = os.path.exists(CACHE_PATH)

# from test_case.md: (case, question, the policy that must be in the top 5)
# None = test_case.md gives no policy, the question runs but is not scored
TEST_CASES = [
    ("1", "What is the role of a fraud specialist", "KB-001"),
    ("2", "What is the role of a supervisor", "KB-001"),
    ("3", "what is the riole of a complaint analyst", "KB-001"),
    ("4", "what is the role of a supervisor", "KB-001"),
    ("5", "Are supervisor and reviewers the same ?", None),
    ("6", "what happens when a customer identity cannot be resolved ?", "KB-001"),
    ("7", "Can you approve multiple case at once ?", "KB-002"),
    ("7b", "Analyst recommends to refund 10.000 CAD dollar. What happens next ?", "KB-002"),
    ("8", "What's the process when a customer was overcharged monthly fee", "KB-003"),
    ("9", "Policies contradictions, what's the next step?", "KB-003"),
    ("10", "Which document is details steps to resolve app connection issues?", "KB-004"),
    ("11", "How to confirm user identity ?", "KB-001"),
    ("12", "What behaviours are blocked ?", "KB-004"),
    ("13", "what explicit customer words or terms enforces human approval regarding mortgage service", "KB-006"),
    ("14", "What MOR-02 states ?", "KB-006"),
    ("15", "What FAQ-015 states ?", "KB-009"),
    ("16", "What happens when a case is overdue ?", "KB-009"),
    ("17", "GIve me the scenarios described in DIG 01 and DIG 02", "KB-004"),
    ("18", "Describre the two scenarios listed in KB-004 document", "KB-004"),
]


# collects one result per question, then writes the report once all the questions ran
@pytest.fixture(scope="module")
def results(funnel, chunks):
    results = []
    yield results
    if results:
        writeReport(results, chunks)


@pytest.mark.parametrize("case, question, expectedSource", TEST_CASES)
def testExpectedPolicyIsInTopFive(funnel, results, case, question, expectedSource):
    stages = runStages(funnel, question)
    finalCandidates = stages[-1][1]
    finalSources = [candidate.chunk.source_id for candidate in finalCandidates]

    if expectedSource is None:
        status = "NOT SCORED"
    elif expectedSource in finalSources:
        status = "PASS"
    else:
        status = "FAIL"

    results.append({
        "case": case,
        "question": question,
        "expected": expectedSource,
        "status": status,
        "finalSources": finalSources,
        "stages": stages,
    })

    if expectedSource is None:
        pytest.skip("test_case.md gives no expected policy for this question")
    assert expectedSource in finalSources, f"{expectedSource} not in the final top {TOP_N}: {finalSources}"


# same steps as run_funnel, but keeps what every stage returned, then picks the context like the app does
def runStages(funnel, question):
    retriever, rerankers = funnel
    stages = []
    candidates = retriever.retrieve(question)
    stages.append((retriever.name, candidates))
    for reranker in rerankers:
        candidates = reranker.rerank(question, candidates)
        stages.append((reranker.name, candidates))
    context = ContextBuilder(CONFIG).select(candidates)
    stages.append(("context (sent to the LLM)", context))
    return stages


# results/<dd_mm_yy>/<id>/, the id counts up per day: 001, 002...
def makeRunFolder():
    dayFolder = RESULTS_DIR / datetime.now().strftime("%d_%m_%y")
    dayFolder.mkdir(parents=True, exist_ok=True)
    numbers = [int(folder.name) for folder in dayFolder.iterdir() if folder.is_dir() and folder.name.isdigit()]
    runId = f"{max(numbers, default=0) + 1:03d}"
    runFolder = dayFolder / runId
    runFolder.mkdir()
    return runFolder, runId


# chunk text has newlines and "|" from the policy tables, which break a markdown table
def cleanText(text, length=100):
    return text[:length].replace("\n", " ").replace("|", "\\|")


def writeReport(results, chunks):
    runFolder, runId = makeRunFolder()
    lines = []

    scored = [result for result in results if result["status"] != "NOT SCORED"]
    passed = [result for result in scored if result["status"] == "PASS"]
    stageNames = [name for name, _ in results[0]["stages"]]

    lines.append(f"# Retrieval test run {runId}")
    lines.append("")
    lines.append(f"- Date: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    lines.append(f"- Provider: {CONFIG.provider}")
    lines.append(f"- Stages: {' -> '.join(stageNames)}")
    lines.append(f"- Pass rule: at least one chunk of the expected policy is in the {TOP_N} context chunks")
    lines.append("")

    lines.append("## Summary")
    lines.append("")
    lines.append(f"**Passed: {len(passed)} / {len(scored)}** ({len(results) - len(scored)} not scored)")
    lines.append("")
    lines.append("| Case | Question | Expected | Final top 5 sources | Result |")
    lines.append("|---|---|---|---|---|")
    for result in results:
        lines.append(f"| {result['case']} | {cleanText(result['question'])} | {result['expected'] or '-'} | "
                     f"{', '.join(result['finalSources'])} | {result['status']} |")
    lines.append("")

    # 1. ingestion: which policy files were read
    documents = PyDocxChunker(CONFIG).read_manifest()
    lines.append("## 1. Ingestion")
    lines.append("")
    lines.append(f"- Policies folder: `{CONFIG.policies_dir}`")
    lines.append(f"- Manifest: `{CONFIG.manifest_path}`")
    lines.append(f"- Approved documents: {len(documents)}")
    lines.append("")
    lines.append("| Source | Title | File |")
    lines.append("|---|---|---|")
    for document in documents:
        lines.append(f"| {document['source_id']} | {document['title']} | {document['relative_path']} |")
    lines.append("")

    # 2. chunking: how many chunks each policy gave
    chunkCounts = Counter(chunk.source_id for chunk in chunks)
    lines.append("## 2. Chunking")
    lines.append("")
    lines.append(f"- Chunk cache: `{CACHE_PATH}`")
    lines.append(f"- Chunks: {'reused from the cache' if CACHE_EXISTED else 'built from the policies in this run'}")
    lines.append(f"- Settings: chunk_size {CONFIG.chunk_size}, tokens_per_chunk {CONFIG.tokens_per_chunk}, "
                 f"min_chunk_chars {CONFIG.min_chunk_chars}")
    lines.append(f"- Total chunks: {len(chunks)}")
    lines.append("")
    lines.append("| Source | Chunks |")
    lines.append("|---|---|")
    for sourceId, count in chunkCounts.items():
        lines.append(f"| {sourceId} | {count} |")
    lines.append("")

    # 3. embedding: what is stored in chroma
    collection = get_chroma_client(CONFIG).get_collection(CONFIG.collection_py)
    stored = collection.get(ids=[chunk.id for chunk in chunks], include=[])
    lines.append("## 3. Embedding")
    lines.append("")
    lines.append(f"- Embed model: {CONFIG.EMBED_MODEL}")
    lines.append(f"- Chroma store: `{CONFIG.chroma_path}`")
    lines.append(f"- Collection: {CONFIG.collection_py}")
    lines.append(f"- Vectors in the collection: {collection.count()}")
    lines.append(f"- Chunks of this run found in the collection: {len(stored['ids'])} / {len(chunks)}")
    lines.append("")

    # 4. retrieval: the top 5 of every stage for every question
    lines.append("## 4. Retrieval")
    lines.append("")
    for result in results:
        sizes = [str(len(candidates)) for _, candidates in result["stages"]]
        lines.append(f"### Case {result['case']}: {result['status']}")
        lines.append("")
        lines.append(f"- Question: {result['question']}")
        lines.append(f"- Expected: {result['expected'] or '-'}")
        lines.append(f"- Funnel: {' -> '.join(sizes)}")
        lines.append("")
        for stageName, candidates in result["stages"]:
            lines.append(f"**{stageName}** ({len(candidates)} kept, top {TOP_N})")
            lines.append("")
            lines.append("| Rank | Source | Score | Expected | Preview |")
            lines.append("|---|---|---|---|---|")
            for rank, candidate in enumerate(candidates[:TOP_N], start=1):
                isExpected = "yes" if candidate.chunk.source_id == result["expected"] else ""
                lines.append(f"| {rank} | {candidate.chunk.source_id} | {candidate.score:.3f} | {isExpected} | "
                             f"{cleanText(candidate.chunk.text)} |")
            lines.append("")

    reportPath = runFolder / f"{runId}_test.md"
    reportPath.write_text("\n".join(lines))
    print(f"\nRetrieval report: {reportPath}")
