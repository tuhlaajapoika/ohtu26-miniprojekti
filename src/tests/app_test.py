import os
import shutil
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid7

from app_library import AppLibrary
from refmanager.app import App
from refmanager.config import DATABASE_FILE_TESTS
from refmanager.db.sqlite_reference_repository import SqliteReferenceRepository
from refmanager.exceptions import UserQuitException
from refmanager.models.reference import AUTHOR_TYPE_PERSON, Article
from refmanager.models.reference_dto import ReferenceDTO
from refmanager.models.reference_types import REFERENCE_TYPES
from stub_db import StubReferenceDatabase
from stub_io import StubIO


class TestAppWithAppLibrary(unittest.TestCase):
    def setUp(self):
        # dict for "number: reference_type"
        self._ref_options = {
            str(number): reference_type
            for number, reference_type in enumerate(REFERENCE_TYPES.values(), start=1)
        }

    def _ref_option_for(self, reference_type):
        """Returns number of the reference type"""
        return next(
            option
            for option, type_name in self._ref_options.items()
            if type_name == reference_type
        )

    def test_app_library_defers_temp_dir_creation(self):
        """Test that creating AppLibrary object does not create a temp directory."""
        with patch("app_library.tempfile.mkdtemp", wraps=tempfile.mkdtemp) as mkdtemp:
            app = AppLibrary()
            self.addCleanup(app.close)
            # Tests: "do not call mkdtemp while library is being constructed"
            mkdtemp.assert_not_called()

    def test_new_reference_using_app_library(self):
        """Test new reference using AppLibrary"""
        app = AppLibrary()
        self.addCleanup(app.close)
        app.input(self._ref_option_for("Kirja"))
        app.input("Clean Code")
        app.input("Robert C. Martin")
        app.input("")  # author_type person
        app.input("2008")
        app.input("Prentice hall")
        app.run_command(command="new")
        self.assertTrue(app.outputs()[-1].startswith("Viite lisätty (ID: "))

    def test_export_reference_using_app_library(self):
        """Test export reference using AppLibrary"""
        app = AppLibrary()
        self.addCleanup(app.close)
        app.input(self._ref_option_for("Kirja"))
        app.input("Clean Code")
        app.input("Robert C. Martin")
        app.input("")  # author_type person
        app.input("2008")
        app.input("Prentice hall")
        app.run_command(command="new")
        self.assertTrue(app.outputs()[-1].startswith("Viite lisätty (ID: "))
        app.run_command(command="export -o app_library_references.bib")


class TestApp(unittest.TestCase):
    def setUp(self):
        self._temp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self._temp_dir)
        self._db_file = os.path.join(self._temp_dir, DATABASE_FILE_TESTS)
        self._repository = StubReferenceDatabase()
        self.addCleanup(self._repository.close)
        self._io = StubIO()

        # "number: reference_type"
        self._ref_options = {
            str(number): reference_type
            for number, reference_type in enumerate(REFERENCE_TYPES.values(), start=1)
        }
        self._app = App(ref_repository=self._repository, io=self._io)

    def _ref_option_for(self, reference_type):
        """Returns number of the reference type"""
        return next(
            option
            for option, type_name in self._ref_options.items()
            if type_name == reference_type
        )

    def _assert_saved_reference_type(self, reference_type):
        row = (
            self._repository.get_db_connection()
            .execute('SELECT type FROM "references"')
            .fetchone()
        )
        self.assertEqual(row["type"], reference_type)

    # Tests using StubDB
    def test_running_command_new_adds_book_reference(self):
        self._io.inputs = [
            self._ref_option_for("Kirja"),
            "Testikirja",
            "Testitekijä",
            "",  # author_type person
            "2024",
            "Testikustantaja",
        ]
        self._app.run(command="new")
        self.assertIn("Viite lisätty", self._io.outputs[-1])
        self._assert_saved_reference_type("Kirja")

    def test_running_command_new_quits_when_zero_is_selected(self):
        self._io.inputs = ["0"]
        with self.assertRaisesRegex(UserQuitException, "Quitting the program."):
            self._app.run(command="new")

    def test_running_command_new_adds_article_referenve(self):
        self._io.inputs = [
            self._ref_option_for("Artikkeli"),
            "testiartikkeli",
            "Testitekijä",
            "",  # author_type person
            "2024",
            "Testilehti",
            "12",
            "3",
            "45-50",
        ]
        self._app.run(command="new")
        self.assertIn("Viite lisätty", self._io.outputs[-1])
        self._assert_saved_reference_type("Artikkeli")

    def test_running_command_new_adds_webpage_reference(self):
        self._io.inputs = [
            self._ref_option_for("Verkkosivu"),
            "testisivu",
            "Testitekijä",
            "2",  # author_type organization
            "2024",
            "https://example.com",
            "21.20.2021",
        ]
        self._app.run(command="new")
        self.assertIn("Viite lisätty", self._io.outputs[-1])
        self._assert_saved_reference_type("Verkkosivu")

    def test_running_command_new_adds_conference_reference(self):
        self._io.inputs = [
            self._ref_option_for("Konferenssijulkaisu"),
            "testijulkaisu",
            "Testitekijä",
            "",  # author_type person
            "2024",
            "testikonferenssi",
        ]
        self._app.run(command="new")
        self.assertIn("Viite lisätty", self._io.outputs[-1])
        self._assert_saved_reference_type("Konferenssijulkaisu")

    def test_running_command_new_adds_thesis_reference(self):
        self._io.inputs = [
            self._ref_option_for("Opinnäytetyö tai väitöskirja"),
            "testityö",
            "Testitekijä",
            "",  # author_type person
            "2024",
            "testiyliopisto",
            "pro gradu",
        ]
        self._app.run(command="new")
        self.assertIn("Viite lisätty", self._io.outputs[-1])
        self._assert_saved_reference_type("Opinnäytetyö tai väitöskirja")

    def test_running_command_list_writes_references_from_repository(self):
        _reference = SimpleNamespace(
            ref_id=1,
            ref_type="Kirja",
            author="Martin",
            author_type=AUTHOR_TYPE_PERSON,
            year=2008,
            title="Clean Code",
            publisher="Prentice Hall",
            tags="",
            doi="",
        )
        _repository = SimpleNamespace(find_all=lambda: [_reference])
        _app = App(ref_repository=_repository, io=self._io)
        _app.run(command="list")
        self.assertEqual(
            self._io.outputs, ["[Kirja]: Martin. Clean Code. Prentice Hall, 2008"]
        )

    def test_running_command_list_passes_filters_to_listing(self):
        _reference = SimpleNamespace(
            ref_id=1,
            ref_type="Kirja",
            author="Martin",
            author_type=AUTHOR_TYPE_PERSON,
            year=2008,
            title="Clean Code",
            publisher="Prentice Hall",
            tags="",
            doi="",
        )
        _repository = SimpleNamespace(find_all=lambda: [_reference])
        _app = App(ref_repository=_repository, io=self._io)
        _app.run(command="list", filters={"year": 1999})
        self.assertEqual(
            self._io.outputs, ["Hakuehtoja vastaavia viitteitä ei löytynyt."]
        )

    def test_export_command_exports_references_matching_to_tags(self):
        with SqliteReferenceRepository(self._db_file, warm_up=False) as repository:
            repository.save(
                ReferenceDTO(
                    ref_id=uuid7(),
                    ref_type=Article.ref_type_label,
                    title="A matching article",
                    author="Alpha Example",
                    year=2025,
                    tags="export",
                )
            )
            repository.save(
                ReferenceDTO(
                    ref_id=uuid7(),
                    ref_type=Article.ref_type_label,
                    title="An other article",
                    author="Bravo Example",
                    year=2024,
                    tags="other",
                )
            )
            output_path = os.path.join(self._temp_dir, "refences_tag_test.bib")
            app = App(ref_repository=repository, io=self._io)

            app.run(command="export", export_path=output_path, tags=["export"])

            with open(output_path, encoding="utf-8") as exported_file:
                bibtex = exported_file.read()
            self.assertIn("@article", bibtex)
            self.assertIn("A matching article", bibtex)
            self.assertNotIn("An other article", bibtex)
            self.assertIn(
                f"Viitteet viety tiedostoon {output_path} (1 kpl).",
                self._io.outputs[-1],
            )

    def test_running_command_new_with_invalid_reference_type(self):
        self._io.inputs = [
            str(len(self._ref_options) + 1),
            self._ref_option_for("Artikkeli"),
            "testiartikkeli",
            "testitekijä",
            "",  # author_type person
            "2024",
            "22",
            "3",
            "38-40",
        ]
        self._app.run(command="new")
        self.assertIn(f"Virheellinen valinta.{os.linesep}", self._io.outputs)

    def test_running_command_new_saves_book_to_sqlite(self):
        _temp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, _temp_dir)
        _db_file = os.path.join(_temp_dir, DATABASE_FILE_TESTS)
        _repository = SqliteReferenceRepository(_db_file, warm_up=False)
        self.addCleanup(_repository.close)
        self._io.inputs = [
            self._ref_option_for("Kirja"),
            "Testikirja",
            "Testitekijä",
            "",  # author_type person
            "2024",
            "Testikustantaja",
        ]
        _app = App(ref_repository=_repository, io=self._io)
        _app.run(command="new")
        _row = (
            _repository.get_db_connection()
            .execute('SELECT title, type FROM "references"')
            .fetchone()
        )
        self.assertEqual(_row["title"], "Testikirja")
        self.assertEqual(_row["type"], "Kirja")
