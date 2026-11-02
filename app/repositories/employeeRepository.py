from sqlalchemy.orm import Session
from sqlalchemy import select, update
from models.models import Employee
from models.Enums import EmployeeRole

class EmployeeRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getEmployeeById(self, employeeId):
        return self.session.get(Employee, employeeId)

    def getEmployees(self):
        return self.session.scalars(select(Employee)).all()

    def getEmployeesByRole(self, role:EmployeeRole):
        return self.session.scalars(
            select(Employee)
            .where(Employee.role == role)
        ).all()

    def addEmployee(self, employeeId, firstName, lastName, email, role:EmployeeRole):
        employee = Employee(
            employeeId=employeeId,
            firstName=firstName,
            lastName=lastName,
            email=email,
            role=role
        )
        self.session.add(employee)
        return employee

    def updateEmployeeEmail(self, employeeId, newEmail):
        result = self.session.execute(
            update(Employee)
            .where(Employee.employeeId == employeeId)
            .values(email=newEmail)
        )
        return result.rowcount

    def getLastEmployeeId(self):
        return self.session.scalars(
            select(Employee.employeeId)
            .order_by(Employee.employeeId.desc())
            .limit(1)
            ).first()

    def commitChanges(self):
        self.session.commit()
