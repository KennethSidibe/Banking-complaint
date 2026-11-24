from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from agent.agentConfig import DEFAULT_PROVIDER
from schemas.toolSchemas import RecommendationDraft

class AgentInvestigationBody(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    complaintId: str = Field(min_length=1, description="The complaint to investigate, e.g. CMP001.")
    analystId: str = Field(min_length=1, description="The analyst the draft is for, e.g. EMP001.")
    provider: Literal["openai", "local"] = Field(DEFAULT_PROVIDER,
                                                 description="openai (costs money, limited) or local (Ollama).")

class AgentTraceStepResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    step: int
    tool: str
    input: dict
    output: str
    seconds: float
    error: str | None = None
    # searchPolicies only: the chunks it returned
    chunkIds: list[str] | None = None

class AgentRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model: str
    modelCalls: int
    inputTokens: int
    outputTokens: int
    # USD on OpenAI (input counted at the full price, cached input is cheaper), 0 for local
    costUsd: float
    trace: list[AgentTraceStepResponse]

class AgentResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    recommendationId: str
    investigationId: str
    draft: RecommendationDraft
    totalSeconds: float
    # exactly what was saved in the recommendation table
    recommendationText: str

class AgentJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    jobId: str
    status: Literal["queued", "running", "done", "failed"]
    complaintId: str
    analystId: str
    provider: str
    # set once the job has started, grows while it runs
    run: AgentRunResponse | None = None
    # only set when status is done
    result: AgentResultResponse | None = None
    # only set when status is failed
    error: str | None = None
    # the audit_log row with this run's trace, set once the run is over (done or failed)
    auditId: int | None = None
