# Runs the investigation agent in the background, like RagService runs the RAG:
# POST /agent/investigations gets a job id straight away (202), GET /agent/investigations/{jobId} shows the job.
# One worker = one run at a time, the others wait in the queue (at most MAX_QUEUED_JOBS).
# Jobs live in memory: a restart loses them (the saved recommendations stay in the database).
#
# Human approval (requireApproval=True): the job stops at "awaitingApproval" with the draft, nothing saved.
#   reviewJob(approved=True)              -> the draft is saved, status "done"
#   reviewJob(approved=False, feedback)   -> the agent fixes the draft in the worker thread, then "awaitingApproval" again
#   rejected MAX_REVIEW_ROUNDS times      -> status "rejected", nothing saved (the trace goes in audit_log)
import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from typing import Callable

from agent import agentConfig
from agent.usageBudget import UsageBudget, worstCaseRunCost
from errors import AgentBudgetExceededError, AgentJobNotFoundError, AgentJobNotAwaitingApprovalError, InvalidInputError

logger = logging.getLogger("complaintApi")

@dataclass
class AgentResult:
    recommendationId: str
    investigationId: str
    # RecommendationDraft, typed loosely so this file doesn't import the agent (langchain) at start
    draft: object
    totalSeconds: float
    # exactly what was saved in recommendation.recommendation_text
    recommendationText: str = ""

@dataclass
class AgentJob:
    jobId: str
    complaintId: str
    analystId: str
    provider: str
    correlationId: str = "unknown"
    status: str = "queued"
    # AgentRun (agent/investigationAgent.py): the trace and the token counts, filled while it runs
    run: object | None = None
    result: AgentResult | None = None
    error: str | None = None
    # the audit_log row holding this run's trace, set when the run is over (done or failed)
    auditId: int | None = None
    # True: the draft waits for a human (reviewJob) before it is saved
    requireApproval: bool = False
    # when the job started running, the total time of a job counts its revisions too
    startedAt: float = 0.0


class AgentService:
    def __init__(self, openToolSession:Callable, openAppSession:Callable, buildTools:Callable,
                 buildRecommendationService:Callable, budget:UsageBudget):
        # the tools read through the agent's read-only MySQL account, the draft is saved with the app's account
        self.openToolSession = openToolSession
        self.openAppSession = openAppSession
        self.buildTools = buildTools
        self.buildRecommendationService = buildRecommendationService
        self.budget = budget
        self.jobs: dict[str, AgentJob] = {}
        self.executor = ThreadPoolExecutor(max_workers=1)
        # the RAG funnel of searchPolicies, loaded by the first search and kept for the next runs
        self.policyFunnel = None

    def createJob(self, complaintId:str, analystId:str, provider:str, correlationId:str, requireApproval:bool = False):
        # API only (USE_LOCAL_MODELS=false, the EC2 server): there is no Ollama there, refuse before queueing
        from RAG.config import USE_LOCAL_MODELS
        if provider == "local" and not USE_LOCAL_MODELS:
            raise InvalidInputError("The local provider is off on this server (USE_LOCAL_MODELS=false), use openai")

        waiting = [job for job in self.jobs.values() if job.status in ("queued", "running")]
        if len(waiting) >= agentConfig.MAX_QUEUED_JOBS:
            raise AgentBudgetExceededError(f"{len(waiting)} investigations are already waiting, try again later")
        self.checkDailyBudget(provider)

        job = AgentJob(jobId=str(uuid.uuid4()), complaintId=complaintId, analystId=analystId,
                       provider=provider, correlationId=correlationId, requireApproval=requireApproval)
        self.jobs[job.jobId] = job
        self.logJob(job, "Agent job queued", time.perf_counter())
        return job

    def startInvestigation(self, complaintId:str, analystId:str, provider:str, correlationId:str = "unknown",
                           requireApproval:bool = False):
        job = self.createJob(complaintId, analystId, provider, correlationId, requireApproval)
        # returns straight away, the job runs in the worker thread
        self.executor.submit(self.runJob, job)
        return job

    def startInvestigationAndWait(self, complaintId:str, analystId:str, provider:str, correlationId:str = "unknown",
                                  timeoutSeconds:float | None = None, requireApproval:bool = False):
        job = self.createJob(complaintId, analystId, provider, correlationId, requireApproval)
        future = self.executor.submit(self.runJob, job)
        try:
            # same queue as startInvestigation, this request just waits for its job to finish
            # (read here, not as the default value: a default is read once, when Python loads the file)
            future.result(timeout=timeoutSeconds or agentConfig.WAIT_SECONDS)
        except TimeoutError:
            # still queued or running: the caller gets the job id and can keep asking with GET
            pass
        return job

    def checkDailyBudget(self, provider:str):
        # only start an OpenAI run if the most it can cost still fits in today's budget
        # (an unpriced model raises here: its cost couldn't be counted)
        if provider == "openai" and self.budget.remainingToday() < worstCaseRunCost(agentConfig.PROVIDER_MODELS[provider]):
            raise AgentBudgetExceededError("Today's OpenAI budget is used up, try tomorrow or use provider local")

    def getJob(self, jobId:str):
        job = self.jobs.get(jobId)
        if job is None:
            raise AgentJobNotFoundError(f"Agent job {jobId} not found")
        return job

    def runJob(self, job:AgentJob):
        # imported here and not at the top: langchain and the providers load only when an agent runs
        from agent.investigationAgent import AgentRun

        job.startedAt = time.perf_counter()
        job.run = AgentRun(complaintId=job.complaintId, provider=job.provider,
                           model=agentConfig.PROVIDER_MODELS[job.provider])
        self.logJob(job, "Agent job started", job.startedAt)
        self.runAgent(job)

    def runAgent(self, job:AgentJob, feedback:str | None = None):
        # feedback None: the first draft. Otherwise: fix the rejected draft with the human's feedback
        from agent.investigationAgent import AgentStopped, InvestigationAgent, buildChatModel

        start = job.startedAt
        job.status = "running"
        try:
            # checked again: other runs may have used the budget while this one waited
            self.checkDailyBudget(job.provider)
            with self.openToolSession() as toolSession:
                tools = self.buildTools(toolSession, self.policyFunnel)
                try:
                    agent = InvestigationAgent(tools, buildChatModel(job.provider), job.provider, self.budget)
                    if feedback is None:
                        agent.investigate(job.run)
                    else:
                        agent.revise(job.run, feedback)
                finally:
                    self.policyFunnel = tools.toolService.policyFunnel

            if job.requireApproval:
                # nothing saved yet: the human decides with reviewJob
                job.status = "awaitingApproval"
                self.logJob(job, "Agent job waiting for approval", start)
            else:
                self.saveResult(job, start)
                self.logJob(job, "Agent job done", start, outcome="success",
                            recommendationId=job.result.recommendationId)
        except (AgentStopped, AgentBudgetExceededError) as e:
            job.error = str(e)
            job.status = "failed"
            self.logJob(job, "Agent job stopped", start, level=logging.WARNING, outcome="failure",
                        errorType=type(e).__name__)
        except Exception as e:
            # only the class name, the message could hold the API key or the complaint text
            job.error = "The investigation failed, check the model provider (OpenAI key or Ollama) and the database"
            job.status = "failed"
            self.logJob(job, "Agent job failed", start, level=logging.ERROR, outcome="failure",
                        errorType=type(e).__name__)

        if job.status == "failed":
            self.saveFailedRun(job, start)

    # ===== HUMAN APPROVAL =====

    def reviewJob(self, jobId:str, approved:bool, feedback:str | None = None):
        job = self.getJob(jobId)
        if job.status != "awaitingApproval":
            raise AgentJobNotAwaitingApprovalError(f"Agent job {jobId} is {job.status}, there is no draft to review")
        if not approved and not feedback:
            # the agent can't fix the draft without knowing what is wrong
            raise InvalidInputError("Say what to change in feedback when you reject the draft")

        job.run.reviews.append({"round": len(job.run.reviews) + 1, "approved": approved, "feedback": feedback})

        if approved:
            self.saveResult(job, job.startedAt)
            self.logJob(job, "Agent job approved and done", job.startedAt, outcome="success",
                        recommendationId=job.result.recommendationId)
            return job

        if len(job.run.reviews) >= agentConfig.MAX_REVIEW_ROUNDS:
            job.status = "rejected"
            job.error = f"The draft was rejected {len(job.run.reviews)} times, nothing was saved"
            self.logJob(job, "Agent job rejected", job.startedAt, outcome="failure")
            self.saveFailedRun(job, job.startedAt, "rejected")
            return job

        # back in the queue: the worker gives the feedback to the agent, then the job waits for approval again
        job.status = "queued"
        self.logJob(job, "Agent job sent back to the agent", job.startedAt)
        self.executor.submit(self.runAgent, job, feedback)
        return job

    def saveResult(self, job:AgentJob, start:float):
        with self.openAppSession() as appSession:
            recommendationService = self.buildRecommendationService(appSession)
            investigation, recommendation, auditLog = recommendationService.saveDraft(
                job.analystId, job.run.draft, job.run.citedChunks(), job.run.model,
                self.runDetails(job, start, "done"))
            # read the ids INSIDE the with: commit() expires the objects, and once the session is closed
            # reading an attribute raises DetachedInstanceError (that failed the first real run, 2026-11-19)
            # result before status, so a "done" job always has its result
            job.result = AgentResult(recommendationId=recommendation.recommendationId,
                                     investigationId=investigation.investigationId,
                                     draft=job.run.draft,
                                     totalSeconds=round(time.perf_counter() - start, 1),
                                     recommendationText=recommendation.recommendationText)
            job.auditId = auditLog.auditId
        job.status = "done"

    def saveFailedRun(self, job:AgentJob, start:float, status:str = "failed"):
        # a failed (or rejected) run keeps its trace too, so a reviewer can see why it stopped and what it cost
        try:
            with self.openAppSession() as appSession:
                auditLog = self.buildRecommendationService(appSession).saveFailedRun(
                    job.complaintId, job.analystId, self.runDetails(job, start, status))
                job.auditId = auditLog.auditId
        except Exception as e:
            # the job is already failed, only the log line says the trace couldn't be saved
            self.logJob(job, "Agent job trace not saved", start, level=logging.ERROR, outcome="failure",
                        errorType=type(e).__name__)

    def runDetails(self, job:AgentJob, start:float, status:str):
        # what goes in audit_log.details: everything a reviewer needs to see why the agent said what it said
        run = job.run
        return {
            "jobId": job.jobId,
            "complaintId": job.complaintId,
            "analystId": job.analystId,
            "performedBy": "investigation agent, launched by the analyst",
            "provider": job.provider,
            "model": run.model if run else None,
            "status": status,
            "error": job.error,
            "modelCalls": run.modelCalls if run else 0,
            "inputTokens": run.inputTokens if run else 0,
            "outputTokens": run.outputTokens if run else 0,
            "costUsd": round(run.costUsd, 6) if run else 0,
            "totalSeconds": round(time.perf_counter() - start, 1),
            "trace": [asdict(step) for step in run.trace] if run else [],
            # the human's decisions, empty when the run didn't need approval
            "reviews": run.reviews if run else [],
        }

    def logJob(self, job:AgentJob, message:str, start:float, level:int = logging.INFO,
               outcome:str = "in_progress", **fields):
        # ids, counts and times only: tool inputs and outputs can hold the complaint narrative
        run = job.run
        logger.log(level, message, extra={
            "correlationId": job.correlationId,
            "operation": "agentJob",
            "outcome": outcome,
            "durationMs": round((time.perf_counter() - start) * 1000, 1),
            "jobId": job.jobId,
            "complaintId": job.complaintId,
            "provider": job.provider,
            "modelCalls": run.modelCalls if run else 0,
            "toolCalls": len(run.trace) if run else 0,
            "inputTokens": run.inputTokens if run else 0,
            "outputTokens": run.outputTokens if run else 0,
            "costUsd": round(run.costUsd, 6) if run else 0,
            **fields,
        })
