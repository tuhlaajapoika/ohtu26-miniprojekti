import tempfile
import unittest
import uuid
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from refmanager.db.sqlite_reference_repository import SqliteReferenceRepository
from refmanager.exceptions import UserQuitException
from refmanager.index import main
from refmanager.models.reference import AUTHOR_TYPE_ORGANIZATION
from refmanager.services.reference_editing import edit_reference
from refmanager.services.reference_runner import EXTRA_FIELDS, ReferenceRunner
from stub_io import StubIO
from tests.fake import FakeRepository, make_fake_ref


class TestEditReferenceRequirements(unittest.TestCase):
    def test_runner_edit_command_updates_reference(self):
        repo = FakeRepository(
            [
                make_fake_ref(
                    ref_id="1",
                    author="Matti Meikäläinen",
                    year=2020,
                    title="Vanha",
                )
            ]
        )
        io = StubIO(["1", "Uusi otsikko", "", "", "", ""])
        runner = ReferenceRunner(repo, io)

        runner.run("edit")

        self.assertEqual(len(repo.saved), 1)
        self.assertEqual(repo.saved[0].title, "Uusi otsikko")
        self.assertEqual(repo.saved[0].author, "Matti Meikäläinen")
        self.assertEqual(repo.saved[0].year, 2020)
        self.assertIn("Viite päivitetty.", io.outputs)

    def test_cli_edit_subcommand_parses_and_runs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            new_io = StubIO(["1", "Alkuperäinen", "Tekijä", "", "2022", "Kustantaja"])
            edit_io = StubIO(["1", "Muokattu", "", "", "", ""])

            with (
                patch("refmanager.index.DATABASE_FILE", db_path),
                patch("refmanager.index.ConsoleIO", return_value=new_io),
                patch("sys.argv", ["refmanager", "new"]),
            ):
                main()

            with (
                patch("refmanager.index.DATABASE_FILE", db_path),
                patch("refmanager.index.ConsoleIO", return_value=edit_io),
                patch("sys.argv", ["refmanager", "edit"]),
            ):
                main()

            self.assertIn("Viite päivitetty.", edit_io.outputs)

            with SqliteReferenceRepository(db_file=db_path, warm_up=False) as repo:
                refs = repo.find_all()
                self.assertTrue(any(ref.title == "Muokattu" for ref in refs))

    def test_edit_retains_values_on_empty_enter(self):
        original = replace(
            make_fake_ref(
                ref_id="1", author="Aino Kirjoittaja", year=2021, title="Kirja"
            ),
            publisher="Otava",
        )
        repo = FakeRepository([original])
        io = StubIO(["1", "", "", "", "", ""])

        edit_reference(repo, io, EXTRA_FIELDS)

        self.assertEqual(len(repo.saved), 1)
        saved = repo.saved[0]
        self.assertEqual(saved.ref_id, "1")
        self.assertEqual(saved.title, "Kirja")
        self.assertEqual(saved.author, "Aino Kirjoittaja")
        self.assertEqual(saved.year, 2021)
        self.assertEqual(saved.publisher, "Otava")

    def test_edit_can_mark_author_as_organization(self):
        original = make_fake_ref(
            ref_id="1", author="Open Container Initiative", year=2025, title="Spec"
        )
        repo = FakeRepository([original])
        io = StubIO(["1", "", "", "2", "", "", ""])

        edit_reference(repo, io, EXTRA_FIELDS)

        self.assertEqual(repo.saved[0].author_type, AUTHOR_TYPE_ORGANIZATION)

    def test_edit_retries_invalid_year_and_shows_ei_asetettu(self):
        original = make_fake_ref(
            ref_id="1", author="Tekijä", year=2020, title="Otsikko"
        )
        repo = FakeRepository([original])
        io = StubIO(["1", "", "", "", "abc", "2024", "WSOY"])

        edit_reference(repo, io, EXTRA_FIELDS)
        print(io.outputs)

        self.assertIn("Anna vuosi", io.outputs)
        self.assertEqual(repo.saved[0].publisher, "WSOY")
        self.assertEqual(repo.saved[0].year, 2024)

    def test_status_when_no_references_exist(self):
        repo = FakeRepository([])
        io = StubIO([])

        edit_reference(repo, io, EXTRA_FIELDS)

        self.assertIn("Ei viitteitä lisätty.", io.outputs)
        self.assertEqual(repo.saved, [])

    def test_status_on_invalid_selection_then_valid(self):
        repo = FakeRepository(
            [make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko")]
        )
        io = StubIO(["99", "1", "Päivitetty", "", "", "", ""])

        edit_reference(repo, io, EXTRA_FIELDS)

        self.assertTrue(any("Ei ole viitettä: '99'." in line for line in io.outputs))
        self.assertIn("Viite päivitetty.", io.outputs)

    def test_status_quits_on_zero_and_quit(self):
        repo = FakeRepository(
            [make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko")]
        )

        with self.assertRaises(UserQuitException):
            edit_reference(repo, StubIO(["0"]), EXTRA_FIELDS)

        with self.assertRaises(UserQuitException):
            edit_reference(repo, StubIO(["1", "0"]), EXTRA_FIELDS)

        with self.assertRaises(UserQuitException):
            edit_reference(repo, StubIO(["1", "quit"]), EXTRA_FIELDS)

        self.assertEqual(repo.saved, [])

    def test_database_saves_updated_reference_without_duplication(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = str(Path(tmpdir) / "refs.db")
            ref_id = uuid.UUID("01950000-0000-7000-8000-000000000001")
            original = replace(
                make_fake_ref(
                    ref_id, author="Aino Kirjoittaja", year=2023, title="Alkuperäinen"
                ),
                publisher="WSOY",
            )

        with SqliteReferenceRepository(db_file=db_file, warm_up=False) as repo:
            repo.save(original)
            edit_reference(
                repo,
                StubIO(["1", "Päivitetty nimi", "", "", "2025", "Tammi"]),
                EXTRA_FIELDS,
            )

        with SqliteReferenceRepository(db_file=db_file, warm_up=False) as repo:
            refs = repo.find_all()
            self.assertEqual(len(refs), 1)
            self.assertEqual(refs[0].ref_id, ref_id)
            self.assertEqual(refs[0].title, "Päivitetty nimi")
            self.assertEqual(refs[0].author, "Aino Kirjoittaja")
            self.assertEqual(refs[0].year, 2025)
            self.assertEqual(refs[0].publisher, "Tammi")

    def test_runner_supports_edit_command(self):
        repo = FakeRepository(
            [
                make_fake_ref(
                    ref_id="1", author="Matti Meikäläinen", year=2020, title="Vanha"
                )
            ]
        )
        io = StubIO(["1", "Uusi", "", "", "", ""])
        runner = ReferenceRunner(repo, io)

        runner.run("edit")

        self.assertEqual(repo.saved[0].title, "Uusi")
        self.assertIn("Viite päivitetty.", io.outputs)

    def test_cli_edit_subcommand_updates_stored_reference_in_sqlite(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "cli_refs.db")
            ref_id = uuid.UUID("01950000-0000-7000-8000-000000000002")
            original = replace(
                make_fake_ref(
                    ref_id=ref_id, author="Tekijä", year=2021, title="Ennen CLI:tä"
                ),
                publisher="Otava",
            )
            with SqliteReferenceRepository(db_file=db_path, warm_up=False) as repo:
                repo.save(original)

            edit_io = StubIO(["1", "Jälkeen CLI:n", "", "", "2024", "Tammi"])
            with (
                patch("refmanager.index.DATABASE_FILE", db_path),
                patch("refmanager.index.ConsoleIO", return_value=edit_io),
                patch("sys.argv", ["refmanager", "edit"]),
            ):
                main()

            with SqliteReferenceRepository(db_file=db_path, warm_up=False) as repo:
                refs = repo.find_all()
                self.assertEqual(len(refs), 1)
                self.assertEqual(refs[0].ref_id, ref_id)
                self.assertEqual(refs[0].title, "Jälkeen CLI:n")
                self.assertEqual(refs[0].year, 2024)
                self.assertEqual(refs[0].publisher, "Tammi")

    def test_status_shows_selection_prompt_and_editing_banner(self):
        repo = FakeRepository(
            [make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko")]
        )
        io = StubIO(["1", "Uusi otsikko", "", "", "", ""])

        edit_reference(repo, io, EXTRA_FIELDS)

        self.assertIn("Valitse muokattava viite:", io.outputs)
        self.assertIn("[0] Lopeta", io.outputs)
        self.assertTrue(
            any(line.startswith("Muokkaat viitettä:") for line in io.outputs)
        )
        self.assertIn("Viite päivitetty.", io.outputs)

    def test_database_updates_only_selected_reference_among_multiple(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = str(Path(tmpdir) / "multi_refs.db")
            id_first = uuid.UUID("01950000-0000-7000-8000-000000000011")
            id_second = uuid.UUID("01950000-0000-7000-8000-000000000012")
            first_ref = make_fake_ref(
                ref_id=id_first,
                author="Ensimmäinen Tekijä",
                year=2019,
                title="Eka kirja",
            )
            second_ref = make_fake_ref(
                ref_id=id_second, author="Toinen Tekijä", year=2020, title="Toka kirja"
            )

            with SqliteReferenceRepository(db_file=db_file, warm_up=False) as repo:
                repo.save(first_ref)
                repo.save(second_ref)
                edit_reference(
                    repo,
                    StubIO(["2", "Muokattu toka kirja", "", "", "2024", ""]),
                    EXTRA_FIELDS,
                )

            with SqliteReferenceRepository(db_file=db_file, warm_up=False) as repo:
                refs = {ref.ref_id: ref for ref in repo.find_all()}
                self.assertEqual(len(refs), 2)
                self.assertEqual(refs[id_first].title, "Eka kirja")
                self.assertEqual(refs[id_first].year, 2019)
                self.assertEqual(refs[id_second].title, "Muokattu toka kirja")
                self.assertEqual(refs[id_second].year, 2024)

    def test_edit_does_not_save_when_cancelled(self):
        repo = FakeRepository(
            [make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko")]
        )

        with self.assertRaises(UserQuitException):
            edit_reference(repo, StubIO(["1", "0"]), EXTRA_FIELDS)

        self.assertEqual(repo.saved, [])


if __name__ == "__main__":
    unittest.main()
