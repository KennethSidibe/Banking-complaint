# Errors the app knows about (specs/error_catalog.md)
# Each one carries its own code and status code, so errorHandlers can turn any of them
# into the same json shape. They inherit from ValueError so the old service tests
# (assertRaises(ValueError)) still pass.

class AppError(ValueError):
    code = "INTERNAL_ERROR"
    statusCode = 500

class CustomerNotFoundError(AppError):
    code = "CUSTOMER_NOT_FOUND"
    statusCode = 404

class ComplaintNotFoundError(AppError):
    code = "COMPLAINT_NOT_FOUND"
    statusCode = 404

# not in the catalog, added the same way as customer / complaint
class EmployeeNotFoundError(AppError):
    code = "EMPLOYEE_NOT_FOUND"
    statusCode = 404

# not in the catalog either
class StatusHistoryNotFoundError(AppError):
    code = "STATUS_HISTORY_NOT_FOUND"
    statusCode = 404

# not in the catalog either, unknown job id on GET /rag/questions/{jobId}
class RagJobNotFoundError(AppError):
    code = "RAG_JOB_NOT_FOUND"
    statusCode = 404

class InvalidStatusTransitionError(AppError):
    code = "INVALID_STATUS_TRANSITION"
    statusCode = 409

# the request is well formed but breaks a business rule (empty complaint text, unknown customer id...)
class InvalidInputError(AppError):
    code = "VALIDATION_ERROR"
    statusCode = 422
