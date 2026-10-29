import unittest
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.databaseManager import engine
from models.models import Employee
from models.Enums import EmployeeRole

class TestEmployee(unittest.TestCase):

    def testLoadEmployees(self):
        with Session(engine) as session:
            employees = session.scalars(select(Employee)).all()

        self.assertGreater(len(employees), 0)

    def testEmployeeRole(self):
        with Session(engine) as session:
            employee = session.scalars(select(Employee)).first()

        self.assertIsInstance(employee.role, EmployeeRole)

if __name__ == "__main__":
    unittest.main()