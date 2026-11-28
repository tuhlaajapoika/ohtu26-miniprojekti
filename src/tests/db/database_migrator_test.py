import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from refmanager.db.database_migrator import DatabaseMigrator


class TestDatabaseMigrator(unittest.TestCase):
    def setUp(self):
        self._temp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self._temp_dir)
        self._connection = sqlite3.connect(":memory:")
        self.addCleanup(self._connection.close)
        self._migration_dir = Path(self._temp_dir)

    def _write_migration(self, filename: str, script: str) -> None:
        (self._migration_dir / filename).write_text(script, encoding="utf-8")

    def test_applies_correctly_numbered_files_and_skips_already_applied_migrations(
        self,
    ):
        self._write_migration(
            "0001_create_references.sql",
            """
            CREATE TABLE "references" (reference_id INTEGER PRIMARY KEY);
            PRAGMA user_version = 1;
            """,
        )
        self._write_migration(
            "0002_add_main_fields.sql",
            """
            ALTER TABLE "references" ADD COLUMN type TEXT;
            ALTER TABLE "references" ADD COLUMN title TEXT;
            ALTER TABLE "references" ADD COLUMN author TEXT;
            PRAGMA user_version = 2;
            """,
        )

        migrator = DatabaseMigrator(self._connection, self._migration_dir)
        migrator.migrate()
        migrator.migrate()  # skips, already applied

        version = self._connection.execute("PRAGMA user_version").fetchone()[0]
        columns = self._connection.execute('PRAGMA table_info("references")').fetchall()
        self.assertEqual(version, 2)
        self.assertEqual(
            [column[1] for column in columns],
            ["reference_id", "type", "title", "author"],
        )
        self.assertFalse(self._connection.in_transaction)

    def test_rejects_all_migrations_when_incorrectly_named_file_is_found(self):
        self._write_migration(
            "0001_create_references.sql",
            """
            CREATE TABLE "references" (reference_id INTEGER PRIMARY KEY);
            PRAGMA user_version = 1;
            """,
        )
        self._write_migration(
            "0002_add_type.sql",
            """
            ALTER TABLE "references" ADD COLUMN type TEXT;
            PRAGMA user_version = 2;
            """,
        )
        self._write_migration(
            "add_title.sql",
            """
            ALTER TABLE "references" ADD COLUMN title TEXT;
            PRAGMA user_version = 3;
            """,
        )

        migrator = DatabaseMigrator(self._connection, self._migration_dir)
        with self.assertRaisesRegex(
            ValueError,
            r"^Migration filename must use.*: add_title\.sql$",
        ):
            migrator.migrate()

        table = self._connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name = 'should_be_rolled_back'"
        ).fetchone()
        version = self._connection.execute("PRAGMA user_version").fetchone()[0]
        columns = self._connection.execute('PRAGMA table_info("references")').fetchall()
        self.assertIsNone(table)
        self.assertEqual(version, 0)
        self.assertEqual([column[1] for column in columns], [])
        self.assertFalse(self._connection.in_transaction)

    def test_rolls_back_failed_migration_and_keeps_previous_version(self):
        self._write_migration("0001_baseline.sql", "PRAGMA user_version = 1;")
        self._write_migration(
            "0002_broken.sql",
            """
            PRAGMA user_version = 2;
            CREATE TABLE should_be_rolled_back (id INTEGER);
            INVALID SQL;
            """,
        )
        migrator = DatabaseMigrator(self._connection, self._migration_dir)

        with self.assertRaises(sqlite3.OperationalError):
            migrator.migrate()

        version = self._connection.execute("PRAGMA user_version").fetchone()[0]
        table = self._connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name = 'should_be_rolled_back'"
        ).fetchone()
        self.assertEqual(version, 1)
        self.assertIsNone(table)
        self.assertFalse(self._connection.in_transaction)

    def test_rejects_migrations_with_duplicate_pragma_version(self):
        self._write_migration(
            "0001_create_references.sql",
            """
            CREATE TABLE "references" (reference_id INTEGER PRIMARY KEY);
            PRAGMA user_version = 1;
            """,
        )
        self._write_migration(
            "0002_add_type.sql",
            """
            ALTER TABLE "references" ADD COLUMN type TEXT;
            PRAGMA user_version = 2;
            """,
        )
        self._write_migration(
            "0003_add_title.sql",
            """
            ALTER TABLE "references" ADD COLUMN title TEXT;
            PRAGMA user_version = 2;
            """,
        )

        migrator = DatabaseMigrator(self._connection, self._migration_dir)
        with self.assertRaises(RuntimeError):
            migrator.migrate()

        version = self._connection.execute("PRAGMA user_version").fetchone()[0]
        columns = self._connection.execute('PRAGMA table_info("references")').fetchall()
        self.assertEqual(version, 2)
        self.assertEqual([column[1] for column in columns], ["reference_id", "type"])
        self.assertFalse(self._connection.in_transaction)

    def test_rejects_migrations_with_the_same_file_numbering(self):
        self._write_migration(
            "0001_create_references.sql",
            """
            CREATE TABLE "references" (reference_id INTEGER PRIMARY KEY);
            PRAGMA user_version = 1;
            """,
        )
        self._write_migration(
            "0002_add_type.sql",
            """
            ALTER TABLE "references" ADD COLUMN type TEXT;
            PRAGMA user_version = 2;
            """,
        )
        self._write_migration(
            "0002_add_title.sql",
            """
            ALTER TABLE "references" ADD COLUMN title TEXT;
            PRAGMA user_version = 3;
            """,
        )

        migrator = DatabaseMigrator(self._connection, self._migration_dir)
        with self.assertRaises(RuntimeError):
            migrator.migrate()

        version = self._connection.execute("PRAGMA user_version").fetchone()[0]
        columns = self._connection.execute('PRAGMA table_info("references")').fetchall()
        self.assertEqual(version, 1)
        self.assertEqual([column[1] for column in columns], ["reference_id"])
        self.assertFalse(self._connection.in_transaction)

    def test_rejects_further_migrations_if_an_incremental_is_missing(self):
        self._write_migration(
            "0001_create_references.sql",
            """
            CREATE TABLE "references" (reference_id INTEGER PRIMARY KEY);
            PRAGMA user_version = 1;
            """,
        )
        self._write_migration(
            "0003_add_type.sql",
            """
            ALTER TABLE "references" ADD COLUMN type TEXT;
            PRAGMA user_version = 3;
            """,
        )

        migrator = DatabaseMigrator(self._connection, self._migration_dir)
        with self.assertRaisesRegex(
            RuntimeError, r"^Missing migration 2 before 0003_add_type.sql$"
        ):
            migrator.migrate()

        version = self._connection.execute("PRAGMA user_version").fetchone()[0]
        columns = self._connection.execute('PRAGMA table_info("references")').fetchall()
        self.assertEqual(version, 1)
        self.assertEqual([column[1] for column in columns], ["reference_id"])
        self.assertFalse(self._connection.in_transaction)
