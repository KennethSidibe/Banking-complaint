import logging
import time
import uuid
from fastapi import Request
from errorHandlers import errorResponse

logger = logging.getLogger("complaintApi")

# runs around every request: correlation id, timing, catches what nothing else caught, one log line
async def correlationIdMiddleware(request: Request, callNext):
    # reuse the caller's id so their logs and ours match, otherwise make a new one
    correlationId = request.headers.get("X-Correlation-ID")
    if not correlationId or len(correlationId) > 64:
        correlationId = str(uuid.uuid4())
    request.state.correlationId = correlationId

    startTime = time.perf_counter()
    errorType = None
    try:
        response = await callNext(request)
    except Exception as e:
        # a bug or something we never planned for. Safe message only, no stack trace
        # only the class name is logged, the message can hold sql values or customer data
        errorType = type(e).__name__
        response = errorResponse(request, 500, "INTERNAL_ERROR", "Something went wrong, contact support with the correlation id")
    durationMs = round((time.perf_counter() - startTime) * 1000, 1)

    # route.path is "/customers/{customerId}" not "/customers/CUS001", logs group by route
    route = request.scope.get("route")
    if route is not None:
        operation = f"{request.method} {route.path}"
    else:
        operation = f"{request.method} unknown route"

    if response.status_code < 400:
        outcome = "success"
        level = logging.INFO
    elif response.status_code < 500:
        outcome = "client_error"
        level = logging.WARNING
    else:
        outcome = "server_error"
        level = logging.ERROR

    logger.log(level, "request finished", extra={
        "correlationId": correlationId,
        "operation": operation,
        "outcome": outcome,
        "statusCode": response.status_code,
        "durationMs": durationMs,
        "errorCode": getattr(request.state, "errorCode", None),
        "errorType": errorType,
    })

    response.headers["X-Correlation-ID"] = correlationId
    return response
