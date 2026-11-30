import unittest
import uuid
from io import StringIO

from bibtexparser import entrypoint

from refmanager.feature.export.reference_exporter import BibtexReferenceExporter
from refmanager.models.reference import Article, Book
from refmanager.models.reference_dto import ReferenceDTO
from refmanager.services.reference_export_service import ReferenceExportService


def make_reference(ref_type=Article.reference_type, **fields):
    values = {
        "ref_id": uuid.uuid7(),
        "ref_type": ref_type,
        "title": "A study of references",
        "author": "Meikäläinen Matti",
        "year": 2025,
    }
    values.update(fields)
    return ReferenceDTO(**values)


class FakeRepository:  # pylint: disable=too-few-public-methods
    def __init__(self, references):
        self.references = references

    def find_all(self):
        return list(self.references)


class TestReferenceExportService(unittest.TestCase):
    def test_selects_articles_before_export(self):
        article = make_reference()
        book = make_reference(ref_type=Book.reference_type)
        destination = StringIO()
        service = ReferenceExportService(
            FakeRepository([article, book]),
            BibtexReferenceExporter(),
        )

        count = service.export_by_type(Article.reference_type, destination)

        self.assertEqual(count, 1)
        library = entrypoint.parse_string(destination.getvalue())
        self.assertEqual(
            [entry.key for entry in library.entries],
            [
                "Meikäläinen2025",
            ],
        )

    def test_rejects_unimplemented_types(self):
        service = ReferenceExportService(
            FakeRepository([make_reference(ref_type=Book.reference_type)]),
            BibtexReferenceExporter(),
        )

        with self.assertRaisesRegex(
            NotImplementedError, f"type: {Book.reference_type}"
        ):
            service.export_by_type(Book.reference_type, StringIO())

    def test_selects_articles_matching_any_requested_tag(self):
        tagged_article = make_reference(tags="python, export")
        other_article = make_reference(tags="java")
        book = make_reference(ref_type=Book.reference_type, tags="export")
        destination = StringIO()
        service = ReferenceExportService(
            FakeRepository([tagged_article, other_article, book]),
            BibtexReferenceExporter(),
        )

        count = service.export_by_type(
            Article.reference_type,
            destination,
            tags=["missing", "EXPORT"],
        )

        self.assertEqual(count, 1)
        library = entrypoint.parse_string(destination.getvalue())
        self.assertEqual(
            [entry.key for entry in library.entries],
            ["Meikäläinen2025"],
        )
