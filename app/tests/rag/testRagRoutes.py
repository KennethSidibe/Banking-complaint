from fastapi.testclient import TestClient

from app import app

# none of these start a job, so no model and no ollama: they run with the normal pytest run

client = TestClient(app)


def testEmptyQuestionIs422():
    response = client.post("/rag/questions", json={"question": ""})

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def testBlankQuestionIs422():
    response = client.post("/rag/questions", json={"question": "    "})

    assert response.status_code == 422


def testMissingQuestionIs422():
    response = client.post("/rag/questions", json={})

    assert response.status_code == 422


def testUnknownJobIs404():
    response = client.get("/rag/questions/not-a-job")

    assert response.status_code == 404
    assert response.json()["code"] == "RAG_JOB_NOT_FOUND"
