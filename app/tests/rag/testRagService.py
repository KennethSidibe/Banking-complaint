import json
import logging

import pytest
from fastapi.testclient import TestClient

from app import app
from dependencies import getRagService
from errors import RagJobNotFoundError
from loggingConfig import JsonFormatter
from services.ragService import RagJob, RagResult, RagService, RagSource

# no model, no ollama, no openai: they run with the normal pytest run
# forced cases replace loadPipeline / answerQuestion on a real RagService,
# so these test the job, the queue, the logs and the routes, never the model


def answerFromPolicies(question, start):
    return RagResult(answer="Supervisor approval is required [1].",
                     sources=[RagSource(number=1, sourceId="BUL-2026-01", title="Bulletin", preview="cad 1, 000. 01")],
                     modelSeconds=0.5,
                     totalSeconds=0.6)


def brokenAnswerQuestion(question, start):
    raise ConnectionError("the provider is down")


def serviceThatAnswers(answerQuestion):
    ragService = RagService()
    # no pipeline to load: it would load the real models
    ragService.loadPipeline = lambda: None
    ragService.answerQuestion = answerQuestion
    return ragService


# collects the complaintApi log lines as json, the same lines the terminal shows
@pytest.fixture
def logLines():
    lines = []
    class ListHandler(logging.Handler):
        def emit(self, record):
            lines.append(json.loads(JsonFormatter().format(record)))
    handler = ListHandler()
    logger = logging.getLogger("complaintApi")
    logger.addHandler(handler)
    yield lines
    logger.removeHandler(handler)


@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides = {}


def testUnknownJobRaisesNotFound():
    with pytest.raises(RagJobNotFoundError):
        RagService().getJob("not-a-job")


def testJobFailsWhenThePipelineBreaks():
    ragService = serviceThatAnswers(brokenAnswerQuestion)

    job = RagJob(jobId="job-1", question="anything")
    # run it here instead of in the worker thread, so the test doesn't have to wait
    ragService.runJob(job)

    assert job.status == "failed"
    assert job.result is None
    assert job.error is not None
    assert "OpenAI key or Ollama" in job.error


def testTerminalShowsLoadingThenTheAnswer(logLines):
    ragService = serviceThatAnswers(answerFromPolicies)

    job = ragService.askQuestionAndWait("Who must approve CAD 1,000.01?", "corr-1")

    messages = [line["message"] for line in logLines if line.get("job_id") == job.jobId]
    assert messages == ["RAG job queued",
                        "RAG job loading the pipeline (first question)",
                        "RAG job crafting the answer",
                        "RAG job done"]
    done = logLines[-1]
    assert done["answer"] == "Supervisor approval is required [1]."
    assert done["sources"] == ["BUL-2026-01"]
    assert done["outcome"] == "success"
    assert done["correlation_id"] == "corr-1"
    for line in logLines:
        assert "duration_ms" in line


def testQuestionIsNeverLogged(logLines):
    ragService = serviceThatAnswers(answerFromPolicies)

    ragService.askQuestionAndWait("My account 12345 was charged twice", "corr-2")

    assert "12345" not in json.dumps(logLines)


def testFailedJobIsLoggedAsAnError(logLines):
    ragService = serviceThatAnswers(brokenAnswerQuestion)

    ragService.askQuestionAndWait("anything", "corr-3")

    failed = logLines[-1]
    assert failed["message"] == "RAG job failed"
    assert failed["level"] == "ERROR"
    assert failed["error_type"] == "ConnectionError"
    # the exception text is not logged
    assert "the provider is down" not in json.dumps(logLines)


def testAnswersRouteReturnsTheFinishedJob(client):
    app.dependency_overrides[getRagService] = lambda: serviceThatAnswers(answerFromPolicies)

    response = client.post("/rag/answers", json={"question": "Who must approve CAD 1,000.01?"})

    assert response.status_code == 200
    job = response.json()
    assert job["status"] == "done"
    assert job["result"]["answer"] == "Supervisor approval is required [1]."
    assert job["result"]["sources"][0]["sourceId"] == "BUL-2026-01"


def testJobLogLinesUseTheRequestCorrelationId(client, logLines):
    app.dependency_overrides[getRagService] = lambda: serviceThatAnswers(answerFromPolicies)

    client.post("/rag/answers", json={"question": "anything"}, headers={"X-Correlation-ID": "from-the-caller"})

    jobLines = [line for line in logLines if line["operation"] == "ragJob"]
    assert len(jobLines) == 4
    assert all(line["correlation_id"] == "from-the-caller" for line in jobLines)
