import os
from urllib import parse
from sqlalchemy import create_engine
import polars as pl
from .secret import load_secrets


class Database:
    def __init__(
        self, driver: str, host: str, port: str, database: str, user: str, password: str
    ):
        odbc_conn_str = f"DRIVER={{{driver}}};SERVER={host},{port};DATABASE={database};UID={user};PWD={password};TrustServerCertificate=yes;Encrypt=yes;"
        params = parse.quote_plus(odbc_conn_str)
        self.connection_string = f"mssql+pyodbc:///?odbc_connect={params}"

    def _connection(self):
        try:
            engine = create_engine(self.connection_string)
            return engine.connect()
        except Exception as e:
            print(f"Failed to open connection: {e}")

    def query(self, query: str) -> pl.DataFrame:
        try:
            with self._connection() as conn:
                return pl.read_database(query=query, connection=conn)
        except Exception as e:
            print(f"Failed to execute query: {e}")
            return pl.DataFrame


if __name__ == "__main__":
    try:
        # Load secrets to environment variables
        load_secrets()

        # Create Database instance
        db = Database(
            os.environ.get("DB_DRIVER"),
            os.environ.get("DB_HOST"),
            os.environ.get("DB_PORT"),
            os.environ.get("DB_DATABASE"),
            os.environ.get("DB_USER"),
            os.environ.get("DB_PASS"),
        )
        result = db.query("SELECT 'Hello from database!'")
        if result:
            print("✅ Connected and able to query!")
            print(result)
        else:
            print("❌ Failed to connect!")
    except Exception as e:
        print(f"Failed to connect to database: {e}")
