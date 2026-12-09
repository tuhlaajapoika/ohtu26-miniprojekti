import unittest
import uuid
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar
from unittest.mock import patch

from refmanager.exceptions import UserQuitException
from refmanager.models.reference import (
    AUTHOR_TYPE_ORGANIZATION,
    AUTHOR_TYPE_PERSON,
    Article,
)
from refmanager.services.reference_runner import ReferenceRunner
from tests.fake import FakeIO, FakeRepository, make_fake_ref


class TestDeleteReference(unittest.TestCase):
    def test_deletes_selected_reference_when_confirmed(self):
        reference = make_fake_ref(uuid.uuid7())
        repository = FakeRepository([reference])
        io = FakeIO(["1", "k"])
        runner = ReferenceRunner(repository, io)

        runner.delete_reference()

        self.assertEqual(repository.delete_ids, [reference.ref_id])
        self.assertEqual(repository.references, [])
        self.assertIn("Viite poistettu.", io.outputs)

    def test_does_not_delete_reference_when_cancelled(self):
        reference = make_fake_ref(uuid.uuid7())
        repository = FakeRepository([reference])
        io = FakeIO(["1", "e"])
        runner = ReferenceRunner(repository, io)

        runner.delete_reference()

        self.assertEqual(repository.delete_ids, [])
        self.assertEqual(repository.references, [reference])
        self.assertIn("Poistaminen peruutettu.", io.outputs)

    def test_empty_repository_does_not_ask_for_selection(self):
        repository = FakeRepository([])
        io = FakeIO([])
        runner = ReferenceRunner(repository, io)

        runner.delete_reference()

        self.assertEqual(repository.delete_ids, [])
        self.assertIn("Ei viitteitä lisätty.", io.outputs)

    def test_delete_command_calls_delete_reference(self):
        reference = make_fake_ref(uuid.uuid7())
        repository = FakeRepository([reference])
        io = FakeIO(["1", "k"])
        runner = ReferenceRunner(repository, io)

        runner.run("delete")

        self.assertEqual(repository.delete_ids, [reference.ref_id])

    def test_invalid_selection_then_valid_selection(self):
        reference = make_fake_ref(uuid.uuid7())
        repository = FakeRepository([reference])
        io = FakeIO(["x", "1", "k"])
        runner = ReferenceRunner(repository, io)

        runner.delete_reference()

        self.assertEqual(repository.delete_ids, [reference.ref_id])
        self.assertTrue(any("Virheellinen valinta." in output for output in io.outputs))

    def test_quit_when_selecting_reference_to_delete(self):
        reference = make_fake_ref(uuid.uuid7())
        repository = FakeRepository([reference])
        io = FakeIO(["0"])
        runner = ReferenceRunner(repository, io)

        with self.assertRaises(UserQuitException):
            runner.delete_reference()

    def test_incalid_confirmation_does_not_delete_reference(self):
        reference = make_fake_ref(uuid.uuid7())
        repository = FakeRepository([reference])
        io = FakeIO(["1", "x", "e"])
        runner = ReferenceRunner(repository, io)

        runner.delete_reference()

        self.assertEqual(repository.delete_ids, [])
        self.assertEqual(repository.references, [reference])
        self.assertTrue(any("Virheellinen valinta." in output for output in io.outputs))
        self.assertIn("Poistaminen peruutettu.", io.outputs)


class TestListCommand(unittest.TestCase):
    def setUp(self):
        self.repository = FakeRepository(
            [
                replace(
                    make_fake_ref(ref_id=1, title="Clean Code"),
                    author="Robert C. Martin",
                ),
                replace(
                    make_fake_ref(ref_id=2, title="Extreme Programming Explained"),
                    author="Kent Beck",
                ),
            ]
        )
        self.io = FakeIO([])
        self.runner = ReferenceRunner(self.repository, self.io)

    def test_list_without_filters_writes_all_references(self):
        self.runner.run("list")
        self.assertEqual(len(self.io.outputs), 2)

    def test_list_with_filters_writes_only_matching_references(self):
        self.runner.run("list", filters={"author": "beck"})
        self.assertEqual(len(self.io.outputs), 1)
        self.assertIn("Extreme Programming Explained", self.io.outputs[0])

    def test_list_with_no_matches_writes_no_matches_message(self):
        self.runner.run("list", filters={"author": "Knuth"})
        self.assertEqual(
            self.io.outputs, ["Hakuehtoja vastaavia viitteitä ei löytynyt."]
        )

    def test_list_with_tags_writes_only_tagged_references(self):
        self.repository.references[1] = replace(
            self.repository.references[1], tags="ketterä,ohjelmointi"
        )
        self.runner.run("list", tags=["ketterä"])
        self.assertEqual(len(self.io.outputs), 1)
        self.assertIn("Extreme Programming Explained", self.io.outputs[0])

    def test_list_combines_tags_with_other_filters(self):
        self.repository.references[1] = replace(
            self.repository.references[1], tags="ketterä"
        )
        self.runner.run("list", filters={"author": "martin"}, tags=["ketterä"])
        self.assertEqual(
            self.io.outputs, ["Hakuehtoja vastaavia viitteitä ei löytynyt."]
        )


class TestCreateReferenceTags(unittest.TestCase):
    def test_tags_from_form_are_normalized(self):
        io = FakeIO(
            [
                "2",
                "Clean Code",
                "Robert C. Martin",
                "",  # author_type person
                "2008",
                "Prentice Hall",
                "",
                " koodi, ohjelmointi ,, ",
            ]
        )
        runner = ReferenceRunner(FakeRepository([]), io)

        self.assertEqual(runner.create_reference().tags, "koodi,ohjelmointi")

    def test_author_type_defaults_to_person_when_left_empty(self):
        io = FakeIO(["2", "Clean Code", "Robert C. Martin", "", "2008", "", ""])
        runner = ReferenceRunner(FakeRepository([]), io)

        reference = runner.create_reference(tags=[])

        self.assertEqual(reference.author_type, AUTHOR_TYPE_PERSON)

    def test_organization_author_type_can_be_selected(self):
        io = FakeIO(
            [
                "2",
                "Project",
                "Open Container Initiative",
                "2",  # author_type organization
                "2025",
                "",
                "",
            ]
        )
        runner = ReferenceRunner(FakeRepository([]), io)

        reference = runner.create_reference(tags=[])

        self.assertEqual(reference.author_type, AUTHOR_TYPE_ORGANIZATION)

    def test_tags_can_be_left_empty(self):
        io = FakeIO(
            [
                "2",
                "Clean Code",
                "Robert C. Martin",
                "",  # author_type person
                "2008",
                "Prentice Hall",
                "",
                "",
            ]
        )
        runner = ReferenceRunner(FakeRepository([]), io)

        self.assertEqual(runner.create_reference().tags, "")

    def test_tag_argument_skips_the_tag_question(self):
        io = FakeIO(
            [
                "2",
                "Clean Code",
                "Robert C. Martin",
                "",  # author_type person
                "2008",
                "Prentice Hall",
                "",
            ]
        )
        runner = ReferenceRunner(FakeRepository([]), io)

        reference = runner.create_reference(tags=["koodi", "ohjelmointi"])

        self.assertEqual(reference.tags, "koodi,ohjelmointi")
        self.assertEqual(io.inputs, [])


class TestExportOverwrite(unittest.TestCase):
    def test_existing_file_is_preserved_when_overwrite_is_declined(self):
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "references.bib"
            path.write_text("existing content", encoding="utf-8")
            io = FakeIO(["e"])
            repository = FakeRepository([])
            runner = ReferenceRunner(repository, io)

            runner.run("export", export_path=path)

            self.assertEqual(path.read_text(encoding="utf-8"), "existing content")
            self.assertIn("Vienti peruutettu.", io.outputs)

    def test_existing_file_is_replaced_after_confirmation(self):
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "references.bib"
            path.write_text("existing content", encoding="utf-8")
            reference = make_fake_ref(
                ref_id=uuid.uuid7(),
                ref_type=Article.ref_type_label,
                author="Matti Virtanen",
                title="A New Article",
                year=2025,
            )
            io = FakeIO(["k"])
            runner = ReferenceRunner(FakeRepository([reference]), io)

            runner.run("export", export_path=path)

            content = path.read_text(encoding="utf-8")
            self.assertNotEqual(content, "existing content")
            self.assertIn("@article", content)
            self.assertIn("Viitteet viety tiedostoon", io.outputs[-1])

    def test_existing_file_export_is_interrupted_after_wrong_user_input(self):
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "references.bib"
            path.write_text("existing content", encoding="utf-8")
            reference = make_fake_ref(
                ref_id=uuid.uuid7(),
                ref_type=Article.ref_type_label,
                author="Matti Virtanen",
                title="A New Article",
                year=2025,
            )
            io = FakeIO(["z"])
            runner = ReferenceRunner(FakeRepository([reference]), io)
            runner.run("export", export_path=path)
            self.assertIn("Virheellinen valinta.", io.outputs[-1])

            content = path.read_text(encoding="utf-8")
            self.assertEqual(content, "existing content")
            self.assertNotIn("@article", content)


class TestCreateReferenceFromDoi(unittest.TestCase):
    CLIENT = "refmanager.services.doi_reference_adder.CrossrefClient"
    METADATA: ClassVar[dict] = {
        "title": ["Test article"],
        "author": [{"given": "Ada", "family": "Lovelace"}],
        "published": {"date-parts": [[1843]]},
        "DOI": "10.1234/abc",
        "type": "journal-article",
        "container-title": ["Test Journal"],
    }

    def test_invalid_doi_is_rejected_without_fetching(self):
        io = FakeIO(["ei-doi"])
        runner = ReferenceRunner(FakeRepository([]), io)

        with patch(self.CLIENT) as client_class:
            runner.create_reference_from_doi()

        client_class.assert_not_called()
        self.assertIn("Virheellinen DOI", io.outputs[0])

    def test_already_saved_doi_is_not_fetched_again(self):
        existing = make_fake_ref(uuid.uuid7(), doi="https://doi.org/10.1234/ABC")
        repository = FakeRepository([existing])
        io = FakeIO(["10.1234/abc"])
        runner = ReferenceRunner(repository, io)

        with patch(self.CLIENT) as client_class:
            runner.create_reference_from_doi()

        client_class.assert_not_called()
        self.assertIn("Viite tällä DOI:lla on jo tallennettu:", io.outputs)
        self.assertEqual(repository.saved, [])

    def test_new_doi_is_fetched_and_saved_after_confirmation(self):
        repository = FakeRepository([])
        io = FakeIO(["10.1234/abc", "k"])
        runner = ReferenceRunner(repository, io)

        with patch(self.CLIENT) as client_class:
            client_class.return_value.fetch.return_value = self.METADATA
            runner.create_reference_from_doi()

        self.assertEqual(len(repository.saved), 1)
        self.assertEqual(repository.saved[0].doi, "10.1234/abc")

    def test_doi_returned_by_crossref_in_other_form_is_checked_too(self):
        existing = make_fake_ref(uuid.uuid7(), doi="10.1234/abc")
        repository = FakeRepository([existing])
        io = FakeIO(["10.1234/abc-alias"])
        runner = ReferenceRunner(repository, io)

        with patch(self.CLIENT) as client_class:
            client_class.return_value.fetch.return_value = self.METADATA
            runner.create_reference_from_doi()

        self.assertEqual(repository.saved, [])
        self.assertIn("Viite tällä DOI:lla on jo tallennettu:", io.outputs)
