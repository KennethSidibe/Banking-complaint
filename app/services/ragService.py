import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import TYPE_CHECKING

from errors import RagJobNotFoundError

# only for the type hints, the real import happens in loadPipeline (see __init__)
if TYPE_CHECKING:
    from RAG.contextBuilder import ContextBuilder
    from RAG.ragTypes import Generator, Reranker, Retriever

logger = logging.getLogger("complaintApi")

@dataclass
class RagSource:
    number: int
    sourceId: str
    title: str
    preview: str

@dataclass
class RagResult:
    answer: str
    sources: list[RagSource]
    modelSeconds: float
    totalSeconds: float

@dataclass
class RagJob:
    jobId: str
    question: str
    # the id of the request that asked, so the job's log lines match the request's
    correlationId: str = "unknown"
    status: str = "loading"
    result: RagResult | None = None
    error: str | None = None


class RagService:
    def __init__(self):
        self.jobs: dict[str, RagJob] = {}
        # one worker = one question at a time, the others wait in its queue
        self.executor = ThreadPoolExecutor(max_workers=1)
        # the RAG modules import torch, langchain, chromadb... (a few seconds, a few hundred MB)
        # so nothing is imported or loaded until the first question, the app starts fast
        self.funnel: tuple[Retriever, list[Reranker]] | None = None
        self.contextBuilder: ContextBuilder | None = None
        self.generator: Generator | None = None

    def createJob(self, question: str, correlationId: str) -> RagJob:
        job = RagJob(jobId=str(uuid.uuid4()), question=question, correlationId=correlationId)
        self.jobs[job.jobId] = job
        self.logJob(job, "RAG job queued", time.perf_counter())
        return job

    def askQuestion(self, question: str, correlationId: str = "unknown") -> RagJob:
        job = self.createJob(question, correlationId)
        # returns straight away, the job runs in the worker thread
        self.executor.submit(self.runJob, job)
        return job

    def askQuestionAndWait(self, question: str, correlationId: str = "unknown", timeoutSeconds: int = 300) -> RagJob:
        job = self.createJob(question, correlationId)
        future = self.executor.submit(self.runJob, job)
        try:
            # same queue as askQuestion, this request just waits for its job to finish
            future.result(timeout=timeoutSeconds)
        except TimeoutError:
            # still loading: the caller gets the job id and can keep asking with GET
            pass
        return job

    def getJob(self, jobId: str) -> RagJob:
        job = self.jobs.get(jobId)
        if job is None:
            raise RagJobNotFoundError(f"RAG job {jobId} not found")
        return job

    def runJob(self, job: RagJob):
        start = time.perf_counter()
        try:
            if self.funnel is None or self.generator is None:
                self.logJob(job, "RAG job loading the pipeline (first question)", start)
                self.loadPipeline()
            self.logJob(job, "RAG job crafting the answer", start)
            # result before status, so a "done" job always has its result
            job.result = self.answerQuestion(job.question, start)
            job.status = "done"
            self.logJob(job, "RAG job done", start, outcome="success",
                        answer=job.result.answer,
                        sources=[source.sourceId for source in job.result.sources],
                        modelSeconds=job.result.modelSeconds,
                        totalSeconds=job.result.totalSeconds)
        except Exception as e:
            # there is no request to send the error back to here, so it goes in the job
            # only the class name is logged, the message could hold the API key or the question
            job.error = "Could not answer the question, check the model provider (OpenAI key or Ollama)"
            job.status = "failed"
            self.logJob(job, "RAG job failed", start, level=logging.ERROR, outcome="failure",
                        errorType=type(e).__name__)

    def loadPipeline(self):
        # imported here and not at the top of the file, see __init__
        from RAG.config import CONFIG
        from RAG.contextBuilder import ContextBuilder
        from RAG.generators import PyGenerator
        from RAG.pipeline import build_funnel
        if self.funnel is None:
            self.funnel = build_funnel(CONFIG)
        self.contextBuilder = ContextBuilder(CONFIG)
        self.generator = PyGenerator(CONFIG)

    def answerQuestion(self, question: str, start: float) -> RagResult:
        from RAG.pipeline import run_funnel
        assert self.funnel is not None and self.contextBuilder is not None and self.generator is not None
        retriever, rerankers = self.funnel

        candidates = run_funnel(question, retriever, rerankers)
        selected = self.contextBuilder.select(candidates)
        context = self.contextBuilder.build(selected)

        modelStart = time.perf_counter()
        answer = self.generator.generate(question, context)
        modelSeconds = time.perf_counter() - modelStart

        sources = []
        for number, candidate in enumerate(selected, start=1):
            chunk = candidate.chunk
            sources.append(RagSource(number=number,
                                     sourceId=chunk.source_id,
                                     title=chunk.title,
                                     preview=chunk.text[:100]))

        # start is when the job left the queue, so totalSeconds includes loading the pipeline on the first question
        return RagResult(answer=answer,
                         sources=sources,
                         modelSeconds=round(modelSeconds, 1),
                         totalSeconds=round(time.perf_counter() - start, 1))

    def logJob(self, job: RagJob, message: str, start: float, level: int = logging.INFO,
               outcome: str = "in_progress", **fields):
        # the question is never logged: it can hold a customer's complaint narrative (specs/logging_requirements.md)
        logger.log(level, message, extra={
            "correlationId": job.correlationId,
            "operation": "ragJob",
            "outcome": outcome,
            "durationMs": round((time.perf_counter() - start) * 1000, 1),
            "jobId": job.jobId,
            **fields,
        })
