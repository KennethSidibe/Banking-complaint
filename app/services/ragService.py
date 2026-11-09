import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from errors import RagJobNotFoundError
from RAG.app_modular_rag import CONFIG, ContextBuilder, PyGenerator, RAG_config, Reranker, Retriever, build_funnel, run_funnel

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
    status: str = "loading"
    result: RagResult | None = None
    error: str | None = None


class RagService:
    def __init__(self, cfg: RAG_config = CONFIG):
        self.cfg = cfg
        self.jobs: dict[str, RagJob] = {}
        # one worker = one question at a time, the others wait in its queue
        # two model calls at once would freeze an 8 GB machine
        self.executor = ThreadPoolExecutor(max_workers=1)
        # loaded by the first question, not when the app starts
        self.funnel: tuple[Retriever, list[Reranker]] | None = None
        self.contextBuilder = ContextBuilder(cfg)
        self.generator = PyGenerator(cfg)

    def askQuestion(self, question: str) -> RagJob:
        job = RagJob(jobId=str(uuid.uuid4()), question=question)
        self.jobs[job.jobId] = job
        # returns straight away, the job runs in the worker thread
        self.executor.submit(self.runJob, job)
        return job

    def getJob(self, jobId: str) -> RagJob:
        job = self.jobs.get(jobId)
        if job is None:
            raise RagJobNotFoundError(f"RAG job {jobId} not found")
        return job

    def runJob(self, job: RagJob):
        try:
            # result before status, so a "done" job always has its result
            job.result = self.answerQuestion(job.question)
            job.status = "done"
        except Exception as e:
            # there is no request to send the error back to here, so it goes in the job
            logger.error("RAG job failed", extra={"operation": "ragJob", "outcome": "failure", "errorType": type(e).__name__})
            job.error = "Could not answer the question, check that Ollama is running"
            job.status = "failed"

    def answerQuestion(self, question: str) -> RagResult:
        start = time.perf_counter()
        if self.funnel is None:
            self.funnel = build_funnel(self.cfg)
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

        # totalSeconds includes loading the models on the first question
        return RagResult(answer=answer,
                         sources=sources,
                         modelSeconds=round(modelSeconds, 1),
                         totalSeconds=round(time.perf_counter() - start, 1))
