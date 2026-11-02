from repositories.employeeRepository import EmployeeRepository
from models.Enums import EmployeeRole

class EmployeeService:
    employeeRepository:EmployeeRepository
    def __init__(self, employeeRepository:EmployeeRepository):
        self.employeeRepository = employeeRepository

    def getAllEmployees(self):
        employees = self.employeeRepository.getEmployees()
        if len(employees) <= 0:
            raise ValueError("Could not retrieve employees")
        return employees

    def getEmployee(self, employeeId:str):
        employee = self.employeeRepository.getEmployeeById(employeeId)
        if employee is None:
            raise ValueError(f"Employee Id not found {employeeId}")
        return employee

    def getEmployeesByRole(self, role:EmployeeRole):
        # converts to an EmployeeRole. Raises Value Error if role invalid
        roleVar = EmployeeRole(role)
        return self.employeeRepository.getEmployeesByRole(roleVar)

    def addEmployee(self, employeeId:str, firstName:str, lastName:str, email:str, role:EmployeeRole):
        if self.employeeRepository.getEmployeeById(employeeId) is not None:
            raise ValueError(f"Employee {employeeId} already exists")

        roleVar = EmployeeRole(role)

        employee = self.employeeRepository.addEmployee(employeeId, firstName, lastName, email, roleVar)
        self.employeeRepository.commitChanges()
        return employee

    def isAnalyst(self, employeeId:str):
        employee = self.getEmployee(employeeId)
        return employee.role == EmployeeRole.ANALYST
