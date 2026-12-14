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


class StubRepository:
    def __init__(self, refs):
        self._refs = list(refs)
        self.deleted = []

    def find_all(self):
        return list(self._refs)

    def delete(self, ref_id):
        self.deleted.append(ref_id)
        self._refs = [r for r in self._refs if r.ref_id != ref_id]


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

    def test_edit_updates_and_normalizes_tags(self):
        original = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko"),
            tags="vanha,tagi",
            publisher="WSOY",
        )
        repo = FakeRepository([original])
        io = StubIO(["1", "", "", "", "", "", " python,  cli ,, "])

        edit_reference(repo, io, EXTRA_FIELDS)

        self.assertEqual(repo.saved[0].tags, "python,cli")

    def test_edit_retains_tags_on_empty_enter(self):
        original = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko"),
            tags="python,sqlite",
            publisher="WSOY",
        )
        repo = FakeRepository([original])
        io = StubIO(["1", "", "", "", "", "", "", ""])

        edit_reference(repo, io, EXTRA_FIELDS)

        self.assertEqual(repo.saved[0].tags, "python,sqlite")

    def test_select_reference_type_prints_selected_option_with_name(self):
        io = StubIO(["2", "Teos", "Tekijä", "", "2020", "", ""])
        runner = ReferenceRunner(FakeRepository([]), io)

        with patch(
            "refmanager.services.reference_runner.REFERENCE_TYPES",
            {"article": "Artikkeli", "book": "Kirja"},
        ):
            reference = runner.create_reference(tags=[])

        self.assertEqual(reference.ref_type, "Kirja")
        self.assertIn("Valittu: [2] 'Kirja'", io.outputs)

    def test_delete_retries_on_empty_or_invalid_input_until_confirmed(self):
        ref = make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Poistettava")
        repo = StubRepository([ref])
        io = StubIO(["1", "", "kyllä", "k"])
        runner = ReferenceRunner(repo, io)

        runner.delete_reference()

        self.assertEqual(repo.find_all(), [])
        self.assertIn("Viite poistettu.", io.outputs)

    def test_delete_retries_on_empty_input_until_cancelled(self):
        ref = make_fake_ref(
            ref_id="1", author="Tekijä", year=2020, title="Säilytettävä"
        )
        repo = StubRepository([ref])
        io = StubIO(["1", "", "e"])
        runner = ReferenceRunner(repo, io)

        runner.delete_reference()

        self.assertEqual(len(repo.find_all()), 1)
        self.assertIn("Poistaminen peruutettu.", io.outputs)


class TestEditReferenceTags(unittest.TestCase):
    def test_edit_specific_tag_directly_when_single_match_exists(self):
        first = replace(
            make_fake_ref(ref_id="1", author="JYU", year=2010, title="Konferenssi"),
            tags="jyu,konferenssi",
        )
        second = replace(
            make_fake_ref(
                ref_id="2", author="Kimmo Järvi", year=2020, title="Koodauskirja"
            ),
            tags="koodaus,coding",
        )
        repo = FakeRepository([first, second])
        io = StubIO(["python"])

        edit_reference(repo, io, EXTRA_FIELDS, tags=["koodaus"])

        self.assertEqual(len(repo.saved), 1)
        self.assertEqual(repo.saved[0].ref_id, "2")
        self.assertEqual(repo.saved[0].tags, "python,coding")
        self.assertEqual(repo.saved[0].title, "Koodauskirja")
        self.assertIn("Tagi päivitetty.", io.outputs)

    def test_edit_specific_tag_avoids_duplicates(self):
        original = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Kirja"),
            tags="koodaus,coding",
        )
        repo = FakeRepository([original])
        io = StubIO(["coding"])

        edit_reference(repo, io, EXTRA_FIELDS, tags=["koodaus"])

        self.assertEqual(len(repo.saved), 1)
        self.assertEqual(repo.saved[0].tags, "coding")

    def test_edit_specific_tag_retains_original_on_empty_enter(self):
        original = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Kirja"),
            tags="koodaus,coding",
        )
        repo = FakeRepository([original])
        io = StubIO([""])

        edit_reference(repo, io, EXTRA_FIELDS, tags=["koodaus"])

        self.assertEqual(repo.saved, [])
        self.assertIn("Ei muutoksia.", io.outputs)

    def test_edit_specific_tag_updates_all_matching_references(self):
        first = replace(
            make_fake_ref(ref_id="1", author="Tekijä A", year=2020, title="Eka"),
            tags="koodaus,a",
        )
        second = replace(
            make_fake_ref(ref_id="2", author="Tekijä B", year=2021, title="Toka"),
            tags="koodaus,b",
        )
        repo = FakeRepository([first, second])
        io = StubIO(["rust"])

        edit_reference(repo, io, EXTRA_FIELDS, tags=["koodaus"])

        self.assertEqual(len(repo.saved), 2)
        self.assertEqual([ref.ref_id for ref in repo.saved], ["1", "2"])
        self.assertEqual([ref.tags for ref in repo.saved], ["rust,a", "rust,b"])

    def test_edit_specific_tag_not_found_cancels_cleanly_on_zero(self):
        original = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Kirja"),
            tags="koodaus,coding",
        )
        repo = FakeRepository([original])
        io = StubIO(["0"])

        with self.assertRaises(UserQuitException):
            edit_reference(repo, io, EXTRA_FIELDS, tags=["puuttuva"])

        self.assertEqual(repo.saved, [])
        self.assertIn("Tagia 'puuttuva' ei löytynyt.", io.outputs)

    def test_edit_specific_tag_quits_on_zero_and_quit(self):
        original = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Kirja"),
            tags="koodaus,coding",
        )
        repo = FakeRepository([original])

        with self.assertRaises(UserQuitException):
            edit_reference(repo, StubIO(["0"]), EXTRA_FIELDS, tags=["koodaus"])

        with self.assertRaises(UserQuitException):
            edit_reference(repo, StubIO(["quit"]), EXTRA_FIELDS, tags=["koodaus"])

        self.assertEqual(repo.saved, [])

    def test_cli_edit_tag_updates_sqlite_without_duplication(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "tag_edit.db")
            id_first = uuid.UUID("01950000-0000-7000-8000-000000000021")
            id_second = uuid.UUID("01950000-0000-7000-8000-000000000022")
            first = replace(
                make_fake_ref(
                    ref_id=id_first, author="JYU", year=2010, title="Konferenssi"
                ),
                tags="jyu,konferenssi",
            )
            second = replace(
                make_fake_ref(
                    ref_id=id_second,
                    author="Kimmo Järvi",
                    year=2020,
                    title="Koodauskirja",
                ),
                tags="koodaus,coding",
            )

            with SqliteReferenceRepository(db_file=db_path, warm_up=False) as repo:
                repo.save(first)
                repo.save(second)

            edit_io = StubIO(["python"])
            with (
                patch("refmanager.index.DATABASE_FILE", db_path),
                patch("refmanager.index.ConsoleIO", return_value=edit_io),
                patch("sys.argv", ["refmanager", "edit", "-t", "koodaus"]),
            ):
                main()

            with SqliteReferenceRepository(db_file=db_path, warm_up=False) as repo:
                refs = {ref.ref_id: ref for ref in repo.find_all()}
                self.assertEqual(len(refs), 2)
                self.assertEqual(refs[id_first].tags, "jyu,konferenssi")
                self.assertEqual(refs[id_second].tags, "python,coding")
                self.assertEqual(refs[id_second].title, "Koodauskirja")

    def test_cli_edit_tag_updates_all_matching_sqlite_references(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "shared_tag_edit.db")
            id_first = uuid.UUID("01950000-0000-7000-8000-000000000031")
            id_second = uuid.UUID("01950000-0000-7000-8000-000000000032")
            first = replace(
                make_fake_ref(
                    ref_id=id_first, author="JYU", year=2010, title="Konferenssi"
                ),
                tags="jyu,koodaus",
            )
            second = replace(
                make_fake_ref(
                    ref_id=id_second,
                    author="Kimmo Järvi",
                    year=2020,
                    title="Koodauskirja",
                ),
                tags="koodaus,coding",
            )

            with SqliteReferenceRepository(db_file=db_path, warm_up=False) as repo:
                repo.save(first)
                repo.save(second)

            edit_io = StubIO(["python"])
            with (
                patch("refmanager.index.DATABASE_FILE", db_path),
                patch("refmanager.index.ConsoleIO", return_value=edit_io),
                patch("sys.argv", ["refmanager", "edit", "--tag", "koodaus"]),
            ):
                main()

            with SqliteReferenceRepository(db_file=db_path, warm_up=False) as repo:
                refs = {ref.ref_id: ref for ref in repo.find_all()}
                self.assertEqual(refs[id_first].tags, "jyu,python")
                self.assertEqual(refs[id_second].tags, "python,coding")
                self.assertEqual(len(refs), 2)

    def test_retries_when_tag_not_found_and_lists_saved_tags(self):
        ref1 = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko 1"),
            tags="jyu,python",
        )
        ref2 = replace(
            make_fake_ref(ref_id="2", author="Tekijä", year=2021, title="Otsikko 2"),
            tags="konferenssi,Python",
        )
        repo = FakeRepository([ref1, ref2])
        io = StubIO(["python", "ohjelmointi"])

        edit_reference(repo, io, EXTRA_FIELDS, tags=["pytho"])

        output_text = "\n".join(io.outputs)
        self.assertIn("Tagia 'pytho' ei löytynyt.", output_text)
        self.assertIn("jyu, python, konferenssi", output_text)
        self.assertEqual(
            [ref.tags for ref in repo.saved],
            ["jyu,ohjelmointi", "konferenssi,ohjelmointi"],
        )

    def test_cancels_retry_loop_with_zero(self):
        ref = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko"),
            tags="python",
        )
        repo = FakeRepository([ref])
        io = StubIO(["0"])

        with self.assertRaises(UserQuitException):
            edit_reference(repo, io, EXTRA_FIELDS, tags=["olematon"])

        self.assertEqual(repo.saved, [])

    def test_empty_input_keeps_existing_tag_without_saving(self):
        ref = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko"),
            tags="python,cli",
        )
        repo = FakeRepository([ref])
        io = StubIO([""])

        edit_reference(repo, io, EXTRA_FIELDS, tags=["python"])

        self.assertEqual(repo.saved, [])
        self.assertIn("Ei muutoksia.", "\n".join(io.outputs))

    def test_replaces_tag_and_deduplicates_resulting_tags(self):
        ref = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko"),
            tags="python,cli,koodaus",
        )
        repo = FakeRepository([ref])
        io = StubIO(["cli"])

        edit_reference(repo, io, EXTRA_FIELDS, tags=["python"])

        self.assertEqual(repo.saved[0].tags, "cli,koodaus")
        self.assertIn("Tagi päivitetty.", "\n".join(io.outputs))

    def test_empty_tag_argument_prompts_again(self):
        ref = replace(
            make_fake_ref(ref_id="1", author="Tekijä", year=2020, title="Otsikko"),
            tags="python",
        )
        repo = FakeRepository([ref])
        io = StubIO(["python", "rust"])

        edit_reference(repo, io, EXTRA_FIELDS, tags=[""])

        self.assertEqual(repo.saved[0].tags, "rust")


if __name__ == "__main__":
    unittest.main()
