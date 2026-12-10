import os
import shutil
import sqlite3
import tempfile
import unittest
import uuid
from dataclasses import fields
from unittest.mock import Mock, patch

from refmanager.config import DATABASE_FILE_TESTS
from refmanager.db.initialize_database import (
    create_tables,
    initialize_database,
    warm_up_database,
)
from refmanager.db.sqlite_reference_repository import SqliteReferenceRepository
from refmanager.models.reference import AUTHOR_TYPE_ORGANIZATION, AUTHOR_TYPE_PERSON
from refmanager.models.reference_dto import ReferenceDTO
from refmanager.models.reference_types import REFERENCE_TYPES


class TestSqliteReferenceRepository(unittest.TestCase):
    """Database tests for the SqliteReferenceRepository class."""

    def setUp(self):
        self._temp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self._temp_dir)
        self._db_file = os.path.join(self._temp_dir, DATABASE_FILE_TESTS)
        self._repository = SqliteReferenceRepository(self._db_file, warm_up=False)
        self.addCleanup(self._repository.close)

    def test_find_by_id_returns_none_when_reference_does_not_exist(self):
        self.assertIsNone(self._repository.find_by_id(uuid.uuid7()))

    def test_save_and_find_by_id(self):
        ref_id = uuid.uuid7()
        reference = ReferenceDTO(
            ref_id=ref_id,
            ref_type="article",
            title="Testing SQLite",
            author="Matti Meikäläinen",
            author_type=AUTHOR_TYPE_ORGANIZATION,
            year=2026,
            publisher="",
        )
        self._repository.save(reference)
        self.assertEqual(self._repository.find_by_id(ref_id), reference)

    def test_save_replaces_existing_reference_with_same_id(self):
        ref_id = uuid.uuid7()
        original = ReferenceDTO(ref_id, "article", "Original", "Keijo", 2020, "")
        updated = ReferenceDTO(
            ref_id, "book", "Updated", "Kaija", 2025, "FreshPublisher"
        )
        self._repository.save(original)
        self._repository.save(updated)
        self.assertEqual(self._repository.find_by_id(ref_id), updated)

    def test_find_all_returns_empty_list_when_no_references(self):
        self.assertEqual(self._repository.find_all(), [])

    def test_warm_up_populates_empty_database_once(self):
        inserted_count = warm_up_database(self._repository.get_db_connection())
        _saved_references = self._repository.find_all()

        self.assertEqual(inserted_count, 10)
        self.assertEqual(len(_saved_references), 10)
        corporate_authors = {
            reference.author
            for reference in _saved_references
            if reference.author_type == AUTHOR_TYPE_ORGANIZATION
        }
        self.assertEqual(
            corporate_authors,
            {"Projects Development Ltd", "Open Container Initiative"},
        )

        # Check that we have samples of all the types
        _saved_ref_types = {reference.ref_type for reference in _saved_references}
        for reference_type in REFERENCE_TYPES.values():
            self.assertIn(reference_type, _saved_ref_types)
        self.assertEqual(
            warm_up_database(self._repository.get_db_connection()),
            0,
        )
        self.assertEqual(len(self._repository.find_all()), 10)

    def test_repository_warms_up_empty_database_by_default(self):
        repository = SqliteReferenceRepository(self._db_file)
        self.addCleanup(repository.close)

        self.assertEqual(len(repository.find_all()), 10)

    def test_warm_up_does_not_add_examples_to_nonempty_database(self):
        existing_reference = ReferenceDTO(
            uuid.uuid7(),
            "book",
            "Existing title",
            "Existing author",
            2025,
        )
        self._repository.save(existing_reference)

        inserted_count = warm_up_database(self._repository.get_db_connection())

        self.assertEqual(inserted_count, 0)
        self.assertEqual(self._repository.find_all(), [existing_reference])

    def test_find_all_returns_all_saved_references_and_in_correct_order(self):
        ref_book = ReferenceDTO(
            uuid.uuid7(),
            "book",
            "Clean Code",
            "Robert C. Martin",
            2008,
            "Prentice Hall",
        )
        ref_article_new = ReferenceDTO(
            uuid.uuid7(),
            "article",
            "Testing SQLite vol. 12",
            "Matti Meikäläinen",
            2026,
            "",
        )
        ref_article_old = ReferenceDTO(
            uuid.uuid7(),
            "article",
            "Testing SQLite vol. 10",
            "Matti Meikäläinen",
            2020,
            "",
        )
        self._repository.save(ref_book)
        self._repository.save(ref_article_new)
        self._repository.save(ref_article_old)
        self.assertEqual(
            self._repository.find_all(), [ref_article_old, ref_article_new, ref_book]
        )

    def test_delete_removes_reference_by_id(self):
        ref_id = uuid.uuid7()
        reference = ReferenceDTO(
            ref_id,
            "article",
            "Testing SQLite",
            "Esimerkki Erkki",
            2026,
            "",
        )
        other_reference = ReferenceDTO(
            uuid.uuid7(),
            "book",
            "Clean Code",
            "Robert C. Martin",
            2008,
            "Prentice Hall",
        )

        self._repository.save(reference)
        self._repository.save(other_reference)

        self._repository.delete(ref_id)

        self.assertIsNone(self._repository.find_by_id(ref_id))
        self.assertEqual(
            self._repository.find_by_id(other_reference.ref_id),
            other_reference,
        )

    def test_delete_raises_error_when_reference_does_no_exist(self):
        ref_id = uuid.uuid7()

        with self.assertRaises(RuntimeError):
            self._repository.delete(ref_id)

    # Failure and rollback operations tests

    def test_database_connection_failure(self):
        with (
            patch(
                "refmanager.db.sqlite_reference_repository.sqlite3.connect",
                side_effect=sqlite3.OperationalError("unable to open database"),
            ),
            self.assertRaises(sqlite3.OperationalError),
        ):
            _test_repository = SqliteReferenceRepository(self._db_file)

    def test_find_all_closing_cursor_when_query_fails(self):
        cursor = Mock()
        cursor.execute.side_effect = sqlite3.OperationalError("injected failure")
        connection = Mock()
        connection.cursor.return_value = cursor

        with (
            patch.object(self._repository, "conn", connection),
            self.assertRaises(sqlite3.OperationalError),
        ):
            self._repository.find_all()

        cursor.close.assert_called_once()

    def test_database_rollback_on_failed_save_operation(self):
        ref_id = uuid.uuid7()
        reference = ReferenceDTO(ref_id, "article", "Title", "Author", 2026, "")

        self._repository.conn.execute("CREATE TABLE rollback_probe (reference_id TEXT)")
        # The trigger runs after a row is inserted into "references" table.
        self._repository.conn.execute("""
            CREATE TRIGGER fail_after_insert
            AFTER INSERT ON "references"
            BEGIN
                INSERT INTO rollback_probe VALUES (NEW.reference_id);
                SELECT RAISE(FAIL, 'injected failure');
            END;
        """)

        with self.assertRaises(sqlite3.IntegrityError):
            self._repository.save(reference)

        self.assertIsNone(self._repository.find_by_id(ref_id))
        self.assertEqual(
            self._repository.conn.execute(
                "SELECT reference_id FROM rollback_probe"
            ).fetchall(),
            [],
        )

    def test_database_rollback_on_failed_delete_operation(self):
        ref_id = uuid.uuid7()
        reference = ReferenceDTO(ref_id, "article", "Title", "Author", 2026, "")
        self._repository.conn.execute("CREATE TABLE rollback_probe (reference_id TEXT)")
        self._repository.save(reference)
        # The trigger runs after a row is deleted from "references".
        self._repository.conn.execute("""
            CREATE TRIGGER fail_after_delete
            AFTER DELETE ON "references"
            BEGIN
                INSERT INTO rollback_probe VALUES (OLD.reference_id);
                SELECT RAISE(FAIL, 'injected failure');
            END;
        """)

        with self.assertRaises(sqlite3.IntegrityError):
            self._repository.delete(ref_id)

        found_reference = self._repository.find_by_id(ref_id)
        self.assertEqual(found_reference, reference)
        self.assertEqual(
            self._repository.conn.execute(
                "SELECT reference_id FROM rollback_probe"
            ).fetchall(),
            [],
        )

    def test_tags_are_saved_and_loaded(self):
        ref_id = uuid.uuid7()
        reference = ReferenceDTO(
            ref_id,
            "book",
            "Clean Code",
            "Robert C. Martin",
            2008,
            "Prentice Hall",
            tags="koodi,ohjelmointi",
        )
        self._repository.save(reference)
        found = self._repository.find_by_id(ref_id)
        assert found is not None
        self.assertEqual(found.tags, "koodi,ohjelmointi")

    def test_migrates_existing_database_without_losing_references(self):
        legacy_db_file = os.path.join(self._temp_dir, "legacy.db")
        ref_id = uuid.uuid7()
        legacy_connection = sqlite3.connect(legacy_db_file)
        try:
            create_tables(legacy_connection)
            legacy_connection.execute(
                """
                INSERT INTO "references" (reference_id, type, title, author, year)
                VALUES (?, ?, ?, ?, ?);
                """,
                (str(ref_id), "book", "Legacy title", "Legacy author", 2000),
            )
            legacy_connection.execute("PRAGMA user_version = 1")
            legacy_connection.commit()
        finally:
            legacy_connection.close()
        with SqliteReferenceRepository(legacy_db_file) as repository:
            found = repository.find_by_id(ref_id)
            version = repository.conn.execute("PRAGMA user_version").fetchone()[0]
            columns = repository.conn.execute(
                'PRAGMA table_info("references")'
            ).fetchall()
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found.title, "Legacy title")
        # Compare columns and the current attribute count of ReferenceDTO
        self.assertEqual(len(columns), len(fields(ReferenceDTO)))
        # tags column is found (but empty)
        self.assertEqual(found.tags, "")
        self.assertEqual(found.doi, "")
        self.assertEqual(found.author_type, AUTHOR_TYPE_PERSON)
        self.assertEqual(version, 4)

    def test_initialize_database_resets_schema_version(self):
        connection = self._repository.get_db_connection()
        connection.execute("PRAGMA user_version = 4")

        initialize_database(connection)

        version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, 0)
