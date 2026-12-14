import os
from pathlib import Path


class _PostgresCursor:
    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, parameters=()):
        return self._cursor.execute(query.replace("?", "%s"), parameters)

    def executemany(self, query, parameters):
        return self._cursor.executemany(query.replace("?", "%s"), parameters)

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()


class _PostgresConnection:
    def __init__(self, connection):
        self._connection = connection

    def cursor(self):
        return _PostgresCursor(self._connection.cursor())

    def commit(self):
        self._connection.commit()

    def close(self):
        self._connection.close()


def get_connection():
    from dotenv import load_dotenv

    env_file = Path(__file__).resolve().parents[1] / ".env.local"
    load_dotenv(env_file, override=False)

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL must be set to the Neon PostgreSQL connection string."
        )

    import psycopg

    connection = psycopg.connect(database_url, connect_timeout=10)
    return _PostgresConnection(connection)
