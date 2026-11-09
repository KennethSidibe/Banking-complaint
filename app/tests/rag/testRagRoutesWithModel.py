import time

import pytest
from fastapi.testclient import TestClient

from app import app
from dependencies import getRagService
from RAG.app_modular_rag import CONFIG, TEST_QUERIES
from services.ragService import RagService

# real models and real ollama, only with: pytest -m rag
pytestmark = pytest.mark.rag


@pytest.fixture
def client(funnel):
    # reuse the funnel the other rag tests loaded, loading the models twice could freeze the machine
    ragService = RagService()
    ragService.funnel = funnel
    app.dependency_overrides[getRagService] = lambda: ragService
    yield TestClient(app)
    app.dependency_overrides = {}


def waitForJob(client, jobId, timeoutSeconds=600):
    # ask again every 2 s until the job is not loading anymore
    deadline = time.time() + timeoutSeconds
    while time.time() < deadline:
        job = client.get(f"/rag/questions/{jobId}").json()
        if job["status"] != "loading":
            return job
        time.sleep(2)
    pytest.fail(f"job {jobId} still loading after {timeoutSeconds} s")


def testQuestionsStartLoadingThenFinishOneAfterTheOther(client):
    first = client.post("/rag/questions", json={"question": TEST_QUERIES[0]})
    second = client.post("/rag/questions", json={"question": TEST_QUERIES[1]})

    assert first.status_code == 202
    assert first.json()["status"] == "loading"
    assert first.json()["result"] is None
    # the second waits in the queue behind the first
    assert client.get(f"/rag/questions/{second.json()['jobId']}").json()["status"] == "loading"

    for response in [first, second]:
        job = waitForJob(client, response.json()["jobId"])
        assert job["status"] == "done", job["error"]

        result = job["result"]
        assert result["answer"].strip()
        assert 0 < len(result["sources"]) <= CONFIG.context_k
        assert result["sources"][0]["number"] == 1
        for source in result["sources"]:
            assert source["sourceId"]
            assert len(source["preview"]) <= 100
        assert 0 < result["modelSeconds"] <= result["totalSeconds"]


def testAnswersRouteReturnsTheFinishedAnswerInOneResponse(client):
    response = client.post("/rag/answers", json={"question": TEST_QUERIES[0]})

    assert response.status_code == 200
    job = response.json()
    assert job["status"] == "done", job["error"]
    assert job["result"]["answer"].strip()
    assert len(job["result"]["sources"]) > 0
