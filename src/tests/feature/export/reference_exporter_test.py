import unittest
from io import StringIO

from bibtexparser import entrypoint

from refmanager.feature.export.reference_exporter import BibtexReferenceExporter
from refmanager.models.reference import Book
from tests.services.reference_export_service_test import make_reference


class TestBibtexReferenceExporter(unittest.TestCase):
    def setUp(self):
        self.exporter = BibtexReferenceExporter()

    def test_maps_article_fields_to_bibtex_fields(self):
        reference = make_reference(
            journal="Journal of Examples",
            volume="12",
            issue="3",
            pages="45-67",
        )

        entry = self.exporter.to_entry(reference)

        self.assertEqual(entry.entry_type, "article")
        self.assertEqual(entry.key, "Meikäläinen2025")
        self.assertEqual(
            {key: field.value for key, field in entry.fields_dict.items()},
            {
                "author": "Meikäläinen Matti",
                "title": "A study of references",
                "year": "2025",
                "journal": "Journal of Examples",
                "volume": "12",
                "number": "3",
                "pages": "45-67",
            },
        )

    def test_omits_empty_optional_fields(self):
        entry = self.exporter.to_entry(make_reference())

        self.assertEqual(
            set(entry.fields_dict),
            {"author", "title", "year"},
        )

    def test_serializes_library_as_valid_bibtex(self):
        reference = make_reference()
        destination = StringIO()

        self.exporter.export([reference], destination)

        library = entrypoint.parse_string(destination.getvalue())
        self.assertEqual(len(library.entries), 1)
        self.assertEqual(library.entries[0].entry_type, "article")
        self.assertEqual(library.entries[0].key, "Meikäläinen2025")
        self.assertEqual(
            library.entries[0].fields_dict["title"].value,
            "A study of references",
        )

    def test_rejects_non_article_types(self):
        with self.assertRaisesRegex(
            ValueError, f"does not support type: {Book.reference_type}"
        ):
            self.exporter.to_entry(make_reference(ref_type=Book.reference_type))

    def test_rejects_unsaved_references_without_ids(self):
        with self.assertRaisesRegex(ValueError, "without a saved reference id"):
            self.exporter.to_entry(make_reference(ref_id=None))

    def test_key_generation_parses_author_field_correctly(self):
        cases = (
            (
                "Vihavainen, Arto and Paksula, Matti and Luukkainen, Matti",
                2011,
                "VPL",
            ),
            ("Lastname Firstname", 2025, "Lastname"),
            ("Lastname, Firstname", 2025, "Lastname"),
            ("Lastname Firstname & Button Benjamin", 2025, "LB"),
            ("Lastname, Firstname & Button, Benjamin", 2025, "LB"),
            ("Lastname, Firstname and Button, Benjamin", 2025, "LB"),
            ("Lastname Firstname and Button Benjamin", 2025, "LB"),
            ("Lastname&Button", 2025, "LB"),
            ("Väinö, Åsa and Öberg, Zoë", 2025, "VÖ"),
        )

        for author, year, expected_name in cases:
            with self.subTest(author=author):
                reference = make_reference(author=author, year=year)

                entry = self.exporter.to_entry(reference)

                self.assertEqual(
                    entry.key,
                    f"{expected_name}{year}",
                )
