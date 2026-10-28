from repositories import complaintRepositories

def getAllComplaints(conn):
    return complaintRepositories.getComplaints(conn)

