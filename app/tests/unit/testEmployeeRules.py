import pytest

from models.models import Employee
from models.Enums import EmployeeRole
from errors import EmployeeNotFoundError

# happy

def testExistingEmployeeIsFound(employeeService):
    assert employeeService.getEmployee("EMP900").role == EmployeeRole.ANALYST

def testNewEmployeeIsSavedWithTheNextId(employeeService, readSaved):
    employee = employeeService.createEmployee("Rae", "Viewer", None, EmployeeRole.REVIEWER)

    assert employee.employeeId == "EMP901"
    assert readSaved(Employee, "EMP901").role == EmployeeRole.REVIEWER

def testEmailChangeIsSaved(employeeService, readSaved):
    employeeService.editEmployeeEmail("EMP900", "new@bank.com")

    assert readSaved(Employee, "EMP900").email == "new@bank.com"

def testEmployeesAreFilteredByRole(employeeService, employeeRepository):
    employeeRepository.addEmployee("EMP901", "Sue", "Pervisor", "sue@bank.com", EmployeeRole.SUPERVISOR)

    supervisors = employeeService.getEmployeesByRole("Supervisor")
    supervisorIds = [employee.employeeId for employee in supervisors]
    assert "EMP901" in supervisorIds
    assert "EMP900" not in supervisorIds

def testNoEmployeesGivesAnEmptyList(employeeService, employeeRepository):
    # the real table is never empty, so this one method pretends it is
    employeeRepository.getEmployees = lambda: []
    assert employeeService.getAllEmployees() == []

# boundary: only the Analyst role counts as an analyst

@pytest.mark.parametrize("role, isAnalyst", [
    (EmployeeRole.ANALYST, True),
    (EmployeeRole.REVIEWER, False),
    (EmployeeRole.MANAGER, False),
    (EmployeeRole.SUPERVISOR, False),
])
def testOnlyAnalystRoleIsAnAnalyst(role, isAnalyst, employeeService, employeeRepository):
    employeeRepository.getEmployeeById("EMP900").role = role
    assert employeeService.isAnalyst("EMP900") == isAnalyst

# failure

def testMissingEmployeeIsReported(employeeService):
    with pytest.raises(EmployeeNotFoundError):
        employeeService.getEmployee("NOPE")

def testEmailChangeForMissingEmployeeIsNotSaved(employeeService):
    with pytest.raises(EmployeeNotFoundError):
        employeeService.editEmployeeEmail("NOPE", "new@bank.com")

@pytest.mark.parametrize("badRole", ["Boss", "analyst", ""])
def testUnknownRoleIsRejected(badRole, employeeService, readSaved):
    with pytest.raises(ValueError):
        employeeService.createEmployee("No", "Body", None, badRole)

    assert readSaved(Employee, "EMP901") is None
