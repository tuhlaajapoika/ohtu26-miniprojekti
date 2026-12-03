import unittest
from io import StringIO
from uuid import uuid7

from bibtexparser import entrypoint

from refmanager.feature.export.reference_exporter import BibtexReferenceExporter
from refmanager.models.reference import Article, Book
from refmanager.services.reference_export_service import ReferenceExportService
from stub_io import StubIO
from tests.fake import FakeIO, FakeRepository, make_fake_ref


class TestReferenceExportService(unittest.TestCase):
    def test_exports_all_references_when_no_tags_are_specified(self):
        article_java = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            author="Matti Virtanen",
            title="A Study of The References",
            year=2025,
            tags="code, java",
        )
        article_python = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            author="Matti Virtanen and Mikko Partanen",
            title="The Last Study of The References",
            year=2026,
            tags="code, python",
        )
        book = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Book.ref_type_label,
            author="Mikko Partanen",
            year=2025,
            tags="linux",
        )
        _repo = FakeRepository([article_java, article_python, book])
        destination = StringIO()
        service = ReferenceExportService(
            io=FakeIO([]),
            repository=_repo,
            exporter=BibtexReferenceExporter(),
        )

        count = service.export(destination)

        self.assertEqual(count, 3)
        library = entrypoint.parse_string(destination.getvalue())
        self.assertEqual(
            [entry.key for entry in library.entries],
            ["Virtanen2025", "VP2026", "Partanen2025"],
        )

    def test_selects_many_references_with_one_tag(self):
        article_java = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            author="Matti Virtanen",
            title="A Study of The References",
            year=2025,
            tags="code, java",
        )
        article_python = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            author="Matti Virtanen and Mikko Partanen",
            title="The Last Study of The References",
            year=2026,
            tags="code, python",
        )
        book = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Book.ref_type_label,
            author="Mikko Partanen",
            year=2025,
            tags="linux",
        )
        destination = StringIO()
        service = ReferenceExportService(
            io=StubIO(),
            repository=FakeRepository([article_java, article_python, book]),
            exporter=BibtexReferenceExporter(),
        )

        count = service.export(
            destination,
            tags=["code"],
        )
        self.assertEqual(count, 2)
        library = entrypoint.parse_string(destination.getvalue())
        self.assertEqual(library.entries[0].entry_type, "article")
        self.assertEqual(library.entries[1].entry_type, "article")
        self.assertEqual(
            [entry.key for entry in library.entries],
            ["Virtanen2025", "VP2026"],
        )

    def test_selects_many_references_with_multiple_tags(self):
        article_java = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            author="Matti Virtanen",
            title="A Study of The References",
            year=2025,
            tags="code, java",
        )
        article_python = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            author="Matti Virtanen and Mikko Partanen",
            title="The Last Study of The References",
            year=2026,
            tags="code, python",
        )
        book = make_fake_ref(
            ref_id=uuid7(),
            author="Mikko Partanen",
            year=2025,
            tags="linux",
        )
        destination = StringIO()
        service = ReferenceExportService(
            io=StubIO(),
            repository=FakeRepository([article_java, article_python, book]),
            exporter=BibtexReferenceExporter(),
        )

        count = service.export(
            destination,
            tags=["code", "LINUX"],
        )
        self.assertEqual(count, 3)
        library = entrypoint.parse_string(destination.getvalue())
        self.assertEqual(library.entries[0].entry_type, "article")
        self.assertEqual(library.entries[1].entry_type, "article")
        self.assertEqual(library.entries[2].entry_type, "book")
        self.assertEqual(
            [entry.key for entry in library.entries],
            ["Virtanen2025", "VP2026", "Partanen2025"],
        )
