from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.exc import IntegrityError, OperationalError
from schemas.errorSchemas import ErrorResponse
from errors import AppError

# codes for the HTTPExceptions FastAPI raises by itself (unknown url, wrong method)
# and the one healthRoutes raises
httpErrorCodes = {
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    503: "DEPENDENCY_UNAVAILABLE",
}

def errorResponse(request: Request, statusCode: int, code: str, message: str):
    correlationId = getattr(request.state, "correlationId", "unknown")
    # the middleware reads it back to put the code in the log line
    request.state.errorCode = code
    body = ErrorResponse(code=code, message=message, correlationId=correlationId)
    return JSONResponse(status_code=statusCode, content=body.model_dump(by_alias=True))

def handleAppError(request: Request, e: AppError):
    # our own errors already know their code and status code
    return errorResponse(request, e.statusCode, e.code, str(e))

def handleHttpError(request: Request, e: StarletteHTTPException):
    code = httpErrorCodes.get(e.status_code, "HTTP_ERROR")
    return errorResponse(request, e.status_code, code, str(e.detail))

def handleValidationError(request: Request, e: RequestValidationError):
    # only name the bad fields, e.errors() also holds what the user sent (could be the complaint text)
    fields = [".".join(str(part) for part in error["loc"]) for error in e.errors()]
    return errorResponse(request, 422, "VALIDATION_ERROR", f"Invalid or missing fields: {', '.join(fields)}")

def handleIntegrityError(request: Request, e: IntegrityError):
    # the db message contains the sql values, never send it back
    return errorResponse(request, 422, "VALIDATION_ERROR", "Request references data that does not exist or conflicts with existing data")

def handleDependencyUnavailable(request: Request, e: OperationalError):
    # OperationalError = could not reach / talk to the database
    return errorResponse(request, 503, "DEPENDENCY_UNAVAILABLE", "Database is unavailable, try again later")
