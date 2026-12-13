import os
import shutil
import tempfile
import unittest
from io import StringIO
from uuid import uuid7

from bibtexparser import entrypoint

from refmanager.config import DATABASE_FILE_TESTS
from refmanager.db.sqlite_reference_repository import SqliteReferenceRepository
from refmanager.feature.export.reference_exporter import BibtexReferenceExporter
from refmanager.models.reference import Article, Book
from refmanager.services.reference_export_service import ReferenceExportService
from stub_io import StubIO
from tests.fake import FakeIO, FakeRepository, make_fake_ref


class TestReferenceExportService(unittest.TestCase):
    def setUp(self):
        self._temp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self._temp_dir)
        self._db_file = os.path.join(self._temp_dir, DATABASE_FILE_TESTS)
        self._repository = SqliteReferenceRepository(self._db_file, warm_up=True)
        self.addCleanup(self._repository.close)

    def test_exports_initialized_database_as_expected_bibtex(self):
        """Test complete expected output to verify"""
        expected_output = """
        @article{Turing1950,
            author = {Turing, Alan M.},
            title = {Computing Machinery and Intelligence},
            year = {1950},
            doi = {10.1093/mind/{LIX}.236.433},
            journal = {Mind}
        }

        @article{CBH1991,
            author = {Collins, Allan and Brown, John Seely and Holum, Ann},
            title = {Cognitive apprenticeship: making thinking visible},
            year = {1991},
            journal = {American Educator},
            volume = {6},
            number = {1},
            pages = {38--46}
        }

        @inproceedings{VPL2011,
            author = {Vihavainen, Arto and Paksula, Matti and Luukkainen, Matti},
            title = {Extreme Apprenticeship Method in Teaching Programming for Beginners},
            year = {2011},
            doi = {10.1145/1953163.1953196},
            booktitle = {{SIGCSE} '11: Proceedings of the 42nd {SIGCSE} technical symposium on Computer science education}
        }

        @article{RT1974,
            author = {Ritchie, Dennis M. and Thompson, Ken},
            title = {The {UNIX} Time-Sharing System},
            year = {1974},
            doi = {10.1145/361011.361061},
            journal = {Communications of the {ACM}},
            volume = {17},
            number = {7},
            pages = {365--375}
        }

        @book{Knuth1984,
            author = {Knuth, Donald E.},
            title = {The {\\TeX}book},
            year = {1984},
            publisher = {Addison-Wesley}
        }

        @mastersthesis{Meikäläinen2000-MyBach,
            author = {Meikäläinen, Maija},
            title = {My Bachelor's Thesis},
            year = {2000},
            school = {University of Jyväskylä},
            type = {Bachelor's thesis}
        }

        @misc{Meikäläinen2000-Master,
            author = {Meikäläinen, Matti},
            title = {Mastering General References},
            year = {2000}
        }

        @misc{Initiative2025,
            author = {{Open Container Initiative}},
            title = {{OCI} Image Format Specification},
            year = {2025},
            howpublished = {\\url{https://specs.opencontainers.org/image-spec/?v=v1.1.1}},
            note = {Accessed: 2026-05-31}
        }

        @misc{Ltd2025,
            author = {{Projects Development Ltd}},
            title = {Reference Manager Project},
            year = {2025},
            howpublished = {\\url{https://example.com/}},
            note = {Accessed: 2026-12-01}
        }

        @book{Martin2008,
            author = {Martin, Robert},
            title = {Clean Code: A Handbook of Agile Software Craftsmanship},
            year = {2008},
            publisher = {Prentice Hall}
        }

        """

        destination = StringIO()
        service = ReferenceExportService(
            io=FakeIO([]),
            repository=self._repository,
            exporter=BibtexReferenceExporter(),
        )
        count = service.export(destination)

        self.assertEqual(count, 10)
        actual_library = entrypoint.parse_string(destination.getvalue())
        expected_library = entrypoint.parse_string(expected_output)
        actual_entries = [
            (
                entry.entry_type,
                entry.key,
                {key: field.value for key, field in entry.fields_dict.items()},
            )
            for entry in actual_library.entries
        ]
        expected_entries = [
            (
                entry.entry_type,
                entry.key,
                {key: field.value for key, field in entry.fields_dict.items()},
            )
            for entry in expected_library.entries
        ]
        self.assertEqual(actual_entries, expected_entries)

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
