# Settings of the investigation agent (Exercise 5.2.2). No heavy imports here: the API schemas read this file.
from pathlib import Path

# ===== PROVIDERS =====
# "openai": OpenAI's API, costs money, limited by the budgets below
# "local":  Ollama on this Mac, free, but slow on 8 GB
PROVIDER_MODELS = {
    "openai": "gpt-6-luna",
    "local": "qwen3-nothink:latest",
}
# used when the request doesn't say which provider
DEFAULT_PROVIDER = "openai"

# ===== DRAFT RULES =====
# when a tool returned one of these errors, a key fact is missing: the draft's confidence can't go above the cap
# (the prompt asks for it too, but the local model ignored it: 70 and 60 on CMP031, 2026-11-19)
MISSING_FACT_ERRORS = {"NO_ACCOUNT_LINKED"}
MISSING_FACT_CONFIDENCE_CAP = 49

# ===== COST GUARDRAILS =====
# A run sends the whole conversation again on every model call, so the cost grows with each tool call.
# These limits stop a run BEFORE a model call that could go over them, they never stop it after.

# model calls in one run (each answer of the model is one call, even when it asks for several tools at once)
MAX_MODEL_CALLS = 10
# longest answer the model may write in one call
MAX_OUTPUT_TOKENS = 1500
# a tool's output is cut after this many characters before the model sees it (e.g. a long transaction list)
MAX_TOOL_OUTPUT_CHARS = 4000
# input + output tokens of one run, all model calls together
RUN_TOKEN_BUDGET = 60_000
# OpenAI prices in USD per 1 million tokens (OpenAI pricing page, 2026-11-19).
# A model missing here can't run: its cost couldn't be counted.
# Cached input is cheaper ($0.01 for gpt-6-luna) but is counted at the full price here, so the real bill
# is a bit lower than what we count, never higher.
OPENAI_PRICES_PER_MILLION = {
    "gpt-6-luna": {"input": 0.10, "output": 0.50},
}
# USD spent on OpenAI in one day, all runs together (counted in OPENAI_USAGE_FILE, so a restart doesn't reset it)
# one run costs about $0.004, at most about $0.012 (see RUN_TOKEN_BUDGET)
DAILY_OPENAI_BUDGET_USD = 0.10
OPENAI_USAGE_FILE = Path(__file__).parent / "openaiUsage.json"
# runs waiting in the queue, a new request past this gets 429
MAX_QUEUED_JOBS = 5
# POST /agent/recommendations waits this long for the draft, then answers with the job still running
# (a local run takes about 1 minute, an OpenAI run about 20 seconds)
WAIT_SECONDS = 300
# seconds before one OpenAI call gives up, and how many times it is retried (each retry costs again)
OPENAI_TIMEOUT_SECONDS = 60
OPENAI_MAX_RETRIES = 1

# ===== HUMAN APPROVAL =====
# a run started with requireApproval stops at "awaitingApproval" with its draft, nothing saved yet.
# The analyst approves (the draft is saved) or rejects with feedback (the agent fixes the draft, then waits again).
# After this many rejections the job ends as "rejected" and nothing is saved.
# The revisions count in the same MAX_MODEL_CALLS and RUN_TOKEN_BUDGET as the first draft.
MAX_REVIEW_ROUNDS = 3
