# Counts the USD spent on OpenAI today, so the agent stops before it goes over the daily budget.
# Kept in a small json file (agent/openaiUsage.json, gitignored): a restart of the app doesn't reset it.
# The file looks like {"date": "2026-11-19", "usd": 0.0123}. A new day starts again from 0.
import json
import threading
from datetime import date
from pathlib import Path

from agent import agentConfig


def openAiCost(model:str, inputTokens:int, outputTokens:int):
    # USD for one call, prices are per million tokens
    prices = agentConfig.OPENAI_PRICES_PER_MILLION.get(model)
    if prices is None:
        raise ValueError(f"No price for {model} in agentConfig.OPENAI_PRICES_PER_MILLION")
    return (inputTokens * prices["input"] + outputTokens * prices["output"]) / 1_000_000


def worstCaseRunCost(model:str):
    # the most one run can cost: the whole RUN_TOKEN_BUDGET, with as much of it as possible as (pricier) output
    maxOutput = min(agentConfig.MAX_MODEL_CALLS * agentConfig.MAX_OUTPUT_TOKENS, agentConfig.RUN_TOKEN_BUDGET)
    return openAiCost(model, agentConfig.RUN_TOKEN_BUDGET - maxOutput, maxOutput)


class UsageBudget:
    def __init__(self, path:Path, dailyLimitUsd:float):
        self.path = path
        self.dailyLimitUsd = dailyLimitUsd
        # the worker thread writes, the request threads read
        self.lock = threading.Lock()

    def usedToday(self):
        with self.lock:
            return self.readUsedToday()

    def remainingToday(self):
        return self.dailyLimitUsd - self.usedToday()

    def add(self, usd:float):
        with self.lock:
            used = self.readUsedToday() + usd
            self.path.write_text(json.dumps({"date": date.today().isoformat(), "usd": used}))

    def readUsedToday(self):
        if not self.path.exists():
            return 0.0
        try:
            saved = json.loads(self.path.read_text())
            if saved.get("date") != date.today().isoformat():
                return 0.0
            return float(saved["usd"])
        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            # a broken file must not give a free budget: count the day as used up
            return self.dailyLimitUsd
