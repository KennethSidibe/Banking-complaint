import json
import logging
from datetime import datetime, timezone

# python name (what we pass in extra={...}) -> name in the log line (specs/logging_requirements.md)
logFields = {
    "correlationId": "correlation_id",
    "operation": "operation",
    "outcome": "outcome",
    "statusCode": "status_code",
    "durationMs": "duration_ms",
    "errorCode": "error_code",
    "errorType": "error_type",
    # RAG job lines (services/ragService.py)
    "jobId": "job_id",
    "answer": "answer",
    "sources": "sources",
    "modelSeconds": "model_seconds",
    "totalSeconds": "total_seconds",
    # agent job lines (services/agentService.py): ids and counts only, never tool inputs or outputs
    "complaintId": "complaint_id",
    "provider": "provider",
    "modelCalls": "model_calls",
    "toolCalls": "tool_calls",
    "inputTokens": "input_tokens",
    "outputTokens": "output_tokens",
    "costUsd": "cost_usd",
    "recommendationId": "recommendation_id",
}

# turns every log record into one line of json
class JsonFormatter(logging.Formatter):
    def format(self, record):
        logLine = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
        }
        for pythonName, logName in logFields.items():
            if hasattr(record, pythonName):
                logLine[logName] = getattr(record, pythonName)
        return json.dumps(logLine)

def setupLogging():
    logger = logging.getLogger("complaintApi")
    # already set up, a 2nd handler would print every line twice
    if logger.handlers:
        return logger

    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    # don't pass the line up to the root logger as well
    logger.propagate = False
    return logger
