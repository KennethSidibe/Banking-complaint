from models.models import Employee

employeeFields = {"employeeId", "firstName", "lastName", "email", "role"}

# positive

def testListIncludesTheSeededEmployee(client):
    response = client.get("/employees/")

    assert response.status_code == 200
    seeded = [employee for employee in response.json() if employee["employeeId"] == "EMP900"]
    assert len(seeded) == 1
    assert set(seeded[0].keys()) == employeeFields
    assert seeded[0]["role"] == "Analyst"

def testCreateSavesTheEmployee(client, readDb):
    response = client.post("/employees/", json={"firstName": "Rae", "lastName": "Viewer", "role": "Reviewer"})

    assert response.status_code == 201
    saved = readDb(Employee, response.json()["employeeId"])
    assert saved.role.value == "Reviewer"
    assert saved.email is None

def testEmailUpdateIsSaved(client, readDb):
    response = client.patch("/employees/EMP900/email", json={"email": "changed@bank.com"})

    assert response.status_code == 200
    assert readDb(Employee, "EMP900").email == "changed@bank.com"

# negative

def testEmailUpdateOfMissingEmployeeIs404(client):
    response = client.patch("/employees/NOPE/email", json={"email": "changed@bank.com"})

    assert response.status_code == 404
    assert response.json()["code"] == "EMPLOYEE_NOT_FOUND"

def testCreateWithUnknownRoleIs422(client):
    response = client.post("/employees/", json={"firstName": "No", "lastName": "Body", "role": "Boss"})

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
