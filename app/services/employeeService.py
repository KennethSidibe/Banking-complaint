from repositories.employeeRepository import EmployeeRepository
from models.Enums import EmployeeRole
from errors import EmployeeNotFoundError

class EmployeeService:
    employeeRepository:EmployeeRepository
    def __init__(self, employeeRepository:EmployeeRepository):
        self.employeeRepository = employeeRepository

    def getAllEmployees(self):
        # empty list is fine, it just means there are no employees yet
        return self.employeeRepository.getEmployees()

    def getEmployee(self, employeeId:str):
        employee = self.employeeRepository.getEmployeeById(employeeId)
        if employee is None:
            raise EmployeeNotFoundError(f"Employee Id not found {employeeId}")
        return employee

    def getEmployeesByRole(self, role:EmployeeRole):
        # converts to an EmployeeRole. Raises Value Error if role invalid
        roleVar = EmployeeRole(role)
        return self.employeeRepository.getEmployeesByRole(roleVar)

    def createEmployee(self, firstName:str, lastName:str, email:str | None, role:EmployeeRole):
        roleVar = EmployeeRole(role)

        lastEmployeeId = self.employeeRepository.getLastEmployeeId()
        newEmployeeId = self.generateNewEmployeeId(lastEmployeeId)
        employee = self.employeeRepository.addEmployee(
            employeeId=newEmployeeId,
            firstName=firstName,
            lastName=lastName,
            email=email,
            role=roleVar
        )
        self.employeeRepository.commitChanges()
        return employee

    def editEmployeeEmail(self, employeeId:str, newEmail:str):
        employee = self.getEmployee(employeeId)

        rowCount = self.employeeRepository.updateEmployeeEmail(employeeId, newEmail)
        if rowCount <= 0:
            raise ValueError("Could not update employee email")

        self.employeeRepository.commitChanges()
        return employee

    def isAnalyst(self, employeeId:str):
        employee = self.getEmployee(employeeId)
        return employee.role == EmployeeRole.ANALYST

    def generateNewEmployeeId(self, lastEmployeeId:str | None):
        # ids look like EMP001, EMP002 ...
        if lastEmployeeId is None:
            return "EMP001"
        number = int(lastEmployeeId[3:])
        return f"EMP{number + 1:03d}"
