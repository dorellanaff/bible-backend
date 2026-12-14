import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from resources.db_connection import _PostgresCursor, get_connection


class CursorStub:
    def execute(self, query, parameters):
        return query, parameters

    def executemany(self, query, parameters):
        return query, parameters


class PostgresCursorTests(unittest.TestCase):
    def test_execute_translates_sqlite_placeholders(self):
        cursor = _PostgresCursor(CursorStub())

        result = cursor.execute("SELECT * FROM verses WHERE id = ?", (7,))

        self.assertEqual(result, ("SELECT * FROM verses WHERE id = %s", (7,)))

    def test_executemany_translates_sqlite_placeholders(self):
        cursor = _PostgresCursor(CursorStub())

        result = cursor.executemany(
            "INSERT INTO versions (name, abbreviation) VALUES (?, ?)",
            [("Name", "N")],
        )

        self.assertEqual(
            result,
            (
                "INSERT INTO versions (name, abbreviation) VALUES (%s, %s)",
                [("Name", "N")],
            ),
        )


class DatabaseConnectionTests(unittest.TestCase):
    def test_requires_shared_neon_database_url(self):
        dotenv = SimpleNamespace(load_dotenv=Mock())
        with (
            patch.dict(os.environ, {"DATABASE_URL": ""}),
            patch.dict(sys.modules, {"dotenv": dotenv}),
        ):
            with self.assertRaisesRegex(RuntimeError, "DATABASE_URL"):
                get_connection()


if __name__ == "__main__":
    unittest.main()
