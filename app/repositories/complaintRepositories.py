from sqlalchemy import text

# Use SQLAlchemy instead of text
# ask to get the latest changes


def getComplaints(conn):
    query = "SELECT * FROM complaint"
    result = conn.execute(text(query))

    rows = result.mappings().all()

    complaints = []
    for row in rows:
        complaints.append(dict(row))

    return complaints

# Testing code

# if __name__ == "__main__":
#     from database.databaseManager import engine
#     with engine.connect() as conn:
#         complaints = getComplaints(conn)
#         print(len(complaints), "complaints")
#         print(complaints[0])


