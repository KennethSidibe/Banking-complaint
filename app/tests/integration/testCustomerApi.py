from models.models import Customer

customerFields = {"customerId", "firstName", "lastName", "segment", "email", "phoneNumber"}

# positive

def testLookupReturnsTheCustomer(client):
    response = client.get("/customers/CUS900")

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == customerFields
    assert body["customerId"] == "CUS900"
    assert body["segment"] == "Retail"

def testCreateSavesTheCustomer(client, readDb):
    response = client.post("/customers/", json={"firstName": "Jane", "lastName": "Doe",
                                                "email": "jane@email.com", "segment": "Business"})

    assert response.status_code == 201
    customerId = response.json()["customerId"]
    saved = readDb(Customer, customerId)
    assert saved is not None
    assert saved.email == "jane@email.com"
    assert saved.segment.value == "Business"

def testEmailUpdateIsSaved(client, readDb):
    response = client.patch("/customers/CUS900/email", json={"email": "changed@email.com"})

    assert response.status_code == 200
    assert response.json()["email"] == "changed@email.com"
    assert readDb(Customer, "CUS900").email == "changed@email.com"

# negative

def testLookupOfMissingCustomerIs404(client):
    response = client.get("/customers/NOPE")

    assert response.status_code == 404
    assert response.json()["code"] == "CUSTOMER_NOT_FOUND"

def testEmailUpdateOfMissingCustomerIs404(client):
    response = client.patch("/customers/NOPE/email", json={"email": "changed@email.com"})

    assert response.status_code == 404
    assert response.json()["code"] == "CUSTOMER_NOT_FOUND"

def testCreateWithMissingFieldsIs422(client):
    response = client.post("/customers/", json={"firstName": "Jane"})

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"

def testCreateWithUnknownSegmentIs422AndSavesNothing(client, dbSession):
    customersBefore = dbSession.query(Customer).count()

    response = client.post("/customers/", json={"firstName": "Jane", "lastName": "Doe",
                                                "email": "jane@email.com", "segment": "Gold"})

    assert response.status_code == 422
    assert dbSession.query(Customer).count() == customersBefore
