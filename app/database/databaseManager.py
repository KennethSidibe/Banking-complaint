import os 
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

ENV_FILE = Path(__file__).parent.parent / "secrets" / ".env.dev"
load_dotenv(ENV_FILE)


"""
    Connection setting to database
"""
url = URL.create(
    "mysql+pymysql",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    database=os.getenv("DB_NAME"),
)

engine = create_engine(url)

def getConnection():
    with engine.begin() as conn:
        yield conn

# Testing code
# if __name__ == "__main__":
#     with engine.connect() as conn:
#         result = conn.execute(text("SELECT 1"))
#         print("Connected! Result:", result.scalar())

#         result = conn.execute(text("SELECT COUNT(*) FROM complaint"))
#         print("Complaints in DB:", result.scalar())