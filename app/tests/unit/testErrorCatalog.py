import pytest

from errors import (AppError, CustomerNotFoundError, ComplaintNotFoundError, EmployeeNotFoundError,
                    StatusHistoryNotFoundError, InvalidStatusTransitionError, InvalidInputError)

# the codes clients rely on (specs/error_catalog.md), they must never change by accident
@pytest.mark.parametrize("errorClass, code, statusCode", [
    (CustomerNotFoundError, "CUSTOMER_NOT_FOUND", 404),
    (ComplaintNotFoundError, "COMPLAINT_NOT_FOUND", 404),
    (InvalidStatusTransitionError, "INVALID_STATUS_TRANSITION", 409),
    (InvalidInputError, "VALIDATION_ERROR", 422),
    (EmployeeNotFoundError, "EMPLOYEE_NOT_FOUND", 404),
    (StatusHistoryNotFoundError, "STATUS_HISTORY_NOT_FOUND", 404),
])
def testErrorKeepsItsCatalogCode(errorClass, code, statusCode):
    error = errorClass("some message")

    assert error.code == code
    assert error.statusCode == statusCode
    # every app error is caught by the one AppError handler
    assert isinstance(error, AppError)
