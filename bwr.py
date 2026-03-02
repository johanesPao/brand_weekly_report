import os
from src.secret import load_secrets
from src.db import Database
import private.query as query

load_secrets()

db = Database(
    os.environ.get("DB_DRIVER"),
    os.environ.get("DB_HOST"),
    os.environ.get("DB_PORT"),
    os.environ.get("DB_DATABASE"),
    os.environ.get("DB_USER"),
    os.environ.get("DB_PASS"),
)

results = db.query(query.sales())

print(results)
