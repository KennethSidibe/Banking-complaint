import pytest

from errors import RagJobNotFoundError
from services.ragService import RagJob, RagService

# no model and no ollama: they run with the normal pytest run


def testUnknownJobRaisesNotFound():
    with pytest.raises(RagJobNotFoundError):
        RagService().getJob("not-a-job")


def testJobFailsWhenThePipelineBreaks():
    ragService = RagService()

    # forced case: what happens when ollama is down in the middle of a question
    def brokenAnswerQuestion(question):
        raise ConnectionError("ollama is down")
    ragService.answerQuestion = brokenAnswerQuestion

    job = RagJob(jobId="job-1", question="anything")
    # run it here instead of in the worker thread, so the test doesn't have to wait
    ragService.runJob(job)

    assert job.status == "failed"
    assert job.result is None
    assert job.error is not None
    assert "Ollama" in job.error
