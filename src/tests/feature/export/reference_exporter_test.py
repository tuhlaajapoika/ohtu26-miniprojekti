import unittest
from io import StringIO
from unittest.mock import Mock
from uuid import UUID, uuid7

from bibtexparser import entrypoint

from refmanager.feature.export.bibtex import entry_builders
from refmanager.feature.export.bibtex.entry_builders import EntryTypeValueError
from refmanager.feature.export.bibtex.field_formatters import (
    check_capitalisation,
    format_bibtex_field,
)
from refmanager.feature.export.reference_exporter import BibtexReferenceExporter
from refmanager.models.reference import (
    AUTHOR_TYPE_ORGANIZATION,
    Article,
    Book,
    Conference,
    Reference,
    Thesis,
    Website,
)
from refmanager.models.reference_dto import ReferenceDTO
from tests.fake import make_fake_ref


class TestBibtexReferenceExporter(unittest.TestCase):
    def setUp(self):
        self.exporter = BibtexReferenceExporter()

    def test_rejects_unimplemented_reference_types(self):
        unknown_ref = make_fake_ref(ref_id=uuid7(), ref_type="N/A")
        with self.assertRaisesRegex(ValueError, "Unsupported reference type: N/A"):
            self.exporter.to_entry(unknown_ref)

    def test_maps_article_fields_to_bibtex_fields(self):
        reference = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            title="A Study of The References",
            author="Matti Virtanen",
            year=2025,
            journal="The Journal of Examples",
            volume="12",
            issue="3",
            pages="45-67",
        )

        entry = self.exporter.to_entry(reference)

        self.assertEqual(entry.entry_type, "article")
        self.assertEqual(entry.key, "Virtanen2025")
        self.assertEqual(
            {key: field.value for key, field in entry.fields_dict.items()},
            {
                "author": "Virtanen, Matti",
                "title": "A Study of The References",
                "year": "2025",
                "journal": "The Journal of Examples",
                "volume": "12",
                "number": "3",
                "pages": "45--67",
            },
        )

    def test_common_fields_and_doi_are_added_for_all_reference_types(self):
        reference_types = (
            Article,
            Book,
            Conference,
            Reference,
            Thesis,
            Website,
        )

        for _ref_type in reference_types:
            reference = make_fake_ref(
                ref_id=uuid7(),
                ref_type=_ref_type.ref_type_label,
                author="Matti Virtanen",
                title="A Shared Title",
                year=2025,
                doi="10.1234/example",
            )

            entry = self.exporter.to_entry(reference)

            fields = entry.fields_dict
            self.assertEqual(fields["author"].value, "Virtanen, Matti")
            self.assertEqual(fields["title"].value, "A Shared Title")
            self.assertEqual(fields["year"].value, "2025")
            self.assertEqual(fields["doi"].value, "10.1234/example")

    def test_doi_field_parsed_as_bare_doi_only(self):
        cases = (
            ("10.1038/nature14539", "10.1038/nature14539"),
            ("10.1145/journal/361011.361061", "10.1145/journal/361011.361061"),
            ("doi:10.1038/nature14539", "10.1038/nature14539"),
            ("https://doi.org/10.1038/nature14539", "10.1038/nature14539"),
            ("https://doi.org/10.5334/dsj-2017-040", "10.5334/dsj-2017-040"),
            ("https://doi.org/10.5334/dsj-2017-040?id=123", "10.5334/dsj-2017-040"),
            ("https://doi.org/10.5334/dsj-2017-040&t=123", "10.5334/dsj-2017-040"),
            (
                "https://api.site.example.com/10.5334/dsj-2017-040?id=123",
                "10.5334/dsj-2017-040",
            ),
            (
                "https://www.example.com/10.5334/dsj-2017-040#page-title",
                "10.5334/dsj-2017-040",
            ),
        )
        for _doi_value, _expected_doi in cases:
            reference = make_fake_ref(
                ref_id=uuid7(),
                ref_type=Article.ref_type_label,
                author="Matti Virtanen",
                title="A Shared Title",
                year=2025,
                doi=_doi_value,
            )
            entry = self.exporter.to_entry(reference)
            self.assertEqual(
                entry.fields_dict["doi"].value,
                _expected_doi,
                msg=f"Unexpected DOI parsing for {_doi_value}",
            )

    def test_formats_string_fields_without_converting_utf8_accents(self):
        reference = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            title="NASA & Gödel",
            author="Matti NASA",
            year=2025,
            journal="Research & Development",
            pages="10_20",
        )

        entry = self.exporter.to_entry(reference)

        self.assertEqual(entry.fields_dict["author"].value, "{NASA}, Matti")
        self.assertEqual(entry.fields_dict["title"].value, r"{NASA} \& Gödel")
        self.assertEqual(
            entry.fields_dict["journal"].value,
            r"Research \& Development",
        )
        self.assertEqual(entry.fields_dict["pages"].value, r"10\_20")

    def test_preserves_latex_math_and_url_values(self):
        ref_one = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Website.ref_type_label,
            title=r"The {\TeX}book and $O(n)$",
            author="Matti Virtanen",
            year=2025,
            url="https://example.org/a_b?x=5&y=6",
        )

        ref_two = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Website.ref_type_label,
            title=r"Improved Bounds for the $O(n \log n)$ Case",
            author="Jyrki Taavitsainen",
            year=1980,
            url="https://example.com/",
        )

        entry_one = self.exporter.to_entry(ref_one)
        entry_two = self.exporter.to_entry(ref_two)

        self.assertEqual(
            entry_one.fields_dict["title"].value,
            r"The {\TeX}book and ${O}(n)$",
        )
        self.assertEqual(
            entry_one.fields_dict["howpublished"].value,
            r"\url{https://example.org/a_b?x=5&y=6}",
        )
        self.assertEqual(
            entry_two.fields_dict["title"].value,
            r"Improved Bounds for the ${O}(n \log n)$ Case",
        )
        self.assertEqual(
            entry_two.fields_dict["howpublished"].value,
            r"\url{https://example.com/}",
        )

    def test_wraps_capital_runs_and_escapes_specials(self):
        self.assertEqual(
            check_capitalisation("NASA and ÅÄÖ"),
            "{NASA} and {ÅÄÖ}",
        )
        self.assertEqual(
            format_bibtex_field(r"# $5 % & _ ~ ^" + "\\"),
            r"\# \$5 \% \& \_ \textasciitilde{} \textasciicircum{}\textbackslash{}",
        )
        self.assertEqual(
            format_bibtex_field(r"{\"a}"),
            r"{\"a}",
        )

    def test_formats_each_author_surname_first_for_bibtex(self):
        reference = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            author="Arto Vihavainen and Matti Paksula and Matti Luukkainen",
            year=2025,
        )

        entry = self.exporter.to_entry(reference)

        self.assertEqual(
            entry.fields_dict["author"].value,
            "Vihavainen, Arto and Paksula, Matti and Luukkainen, Matti",
        )

    def test_preserves_organization_author_as_bibtex_literal(self):
        reference = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            author="Open Container Initiative",
            author_type=AUTHOR_TYPE_ORGANIZATION,
            year=2025,
        )
        destination = StringIO()

        self.exporter.export([reference], destination)

        library = entrypoint.parse_string(destination.getvalue())
        self.assertEqual(
            library.entries[0].fields_dict["author"].value,
            "{Open Container Initiative}",
        )

    def test_maps_thesis_types_to_bibtex_entries(self):
        cases = (
            ("PhD dissertation", "phdthesis", "{PhD} dissertation"),
            ("Väitöskirja", "phdthesis", "{PhD} dissertation"),
            ("Habilitation thesis", "phdthesis", "Habilitation thesis"),
            ("Diplomarbeit", "mastersthesis", "Diplomarbeit"),
            ("German Diplom thesis", "mastersthesis", "Diplomarbeit"),
            ("Licentiate thesis", "mastersthesis", "Licentiate thesis"),
            ("lisensiaatti", "mastersthesis", "Licentiate thesis"),
            ("Pro gradu", "mastersthesis", None),
            ("AMK-opinnäytetyö", "mastersthesis", "Bachelor's thesis"),
            ("Kandidaatintutkielma", "mastersthesis", "Bachelor's thesis"),
            ("", "mastersthesis", None),
        )

        for thesis_type, expected_entry_type, expected_type in cases:
            reference = make_fake_ref(
                ref_id=uuid7(),
                ref_type=Thesis.ref_type_label,
                author="Matti Virtanen",
                year=2025,
                institution="University of Example",
                thesis_type=thesis_type,
            )

            entry = self.exporter.to_entry(reference)

            self.assertEqual(entry.entry_type, expected_entry_type)
            if expected_type is None:
                self.assertNotIn("type", entry.fields_dict)
            else:
                self.assertEqual(
                    entry.fields_dict["type"].value,
                    expected_type,
                )

    def test_omits_empty_optional_fields(self):
        reference = make_fake_ref(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            title="A Study of The References",
            author="Matti Virtanen",
            year=2025,
            journal="The Journal of Examples",
        )
        entry = self.exporter.to_entry(reference)

        self.assertEqual(len(reference.pages), 0)
        self.assertEqual(
            set(entry.fields_dict),
            {"author", "title", "journal", "year"},
        )

    def test_rejects_unsaved_references_without_ids(self):
        with self.assertRaisesRegex(ValueError, "without a saved reference id"):
            self.exporter.to_entry(make_fake_ref(ref_id=None))

    def test_key_generation_parses_author_field_correctly(self):
        cases = (
            (
                "Vihavainen, Arto and Paksula, Matti and Luukkainen, Matti",
                2011,
                "VPL",
            ),
            ("Firstname Lastname", 2025, "Lastname"),
            ("Lastname, Firstname", 2025, "Lastname"),
            ("Firstname Lastname & Martin Fowler", 2025, "LF"),
            ("Lastname, Firstname & Fowler, Martin", 2025, "LF"),
            ("Lastname, Firstname and Fowler, Martin", 2025, "LF"),
            ("Firstname Lastname and Martin Fowler", 2025, "LF"),
            ("Lastname&Fowler", 2025, "LF"),
            ("Väinö, Åsa and Öberg, Zoë", 2025, "VÖ"),
        )

        for author, year, expected_name in cases:
            reference = make_fake_ref(ref_id=uuid7(), author=author, year=year)

            entry = self.exporter.to_entry(reference)

            self.assertEqual(
                entry.key,
                f"{expected_name}{year}",
            )

    def test_handles_citation_key_collision(self):
        """Test BibTex citation key collision when refs' author and year create the same keys"""
        first_id = UUID("11110000-0000-0000-0000-000000001111")
        second_id = UUID("22220000-0000-0000-0000-000000002222")
        references = [
            make_fake_ref(
                ref_id=first_id,
                ref_type=Article.ref_type_label,
                author="Alpha Example",
                year=2025,
                title="Alpha: The Study",
            ),
            make_fake_ref(
                ref_id=second_id,
                ref_type=Article.ref_type_label,
                author="Bravo Example",
                year=2025,
                title="Bravo / A Study",
            ),
        ]
        destination = StringIO()

        self.exporter.export(references, destination)

        library = entrypoint.parse_string(destination.getvalue())
        self.assertEqual(
            [entry.key for entry in library.entries],
            ["Example2025-AlphaT", "Example2025-BravoA"],
        )

    def test_reports_citation_key_collision_when_title_suffixes_match(self):
        """Test reporting when title suffixes cannot resolve duplicate keys."""
        first_id = UUID("11110000-0000-0000-0000-000000001111")
        second_id = UUID("11112222-0000-0000-0000-000000001111")
        references = [
            make_fake_ref(
                ref_id=first_id,
                ref_type=Article.ref_type_label,
                author="Alpha Example",
                year=2025,
                title="Shared first title",
            ),
            make_fake_ref(
                ref_id=second_id,
                ref_type=Article.ref_type_label,
                author="Bravo Example",
                year=2025,
                title="Shared second title",
            ),
        ]
        destination = StringIO()
        with self.assertRaises(ValueError) as raised:
            self.exporter.export(references, destination)

        message = str(raised.exception)
        self.assertIn(
            "BibTeX citation keys still collide after adding title suffixes", message
        )
        self.assertIn("title='Shared first title'", message)
        self.assertIn("author='Alpha Example'", message)
        self.assertIn(str(first_id), message)
        self.assertIn("title='Shared second title'", message)
        self.assertIn("author='Bravo Example'", message)
        self.assertIn(str(second_id), message)


class TestMockBibtexReferenceExporter(unittest.TestCase):
    def test_builders_raise_entry_type_error_for_mismatched_reference_types(self):
        cases = (
            (entry_builders.build_article_entry, Book.ref_type_label, "@article"),
            (entry_builders.build_book_entry, Article.ref_type_label, "@book"),
            (
                entry_builders.build_conference_entry,
                Reference.ref_type_label,
                "@inproceedings",
            ),
            (
                entry_builders.build_thesis_entry,
                Article.ref_type_label,
                "@phdthesis OR @mastersthesis",
            ),
            (entry_builders.build_website_entry, Article.ref_type_label, "@misc"),
            (entry_builders.build_misc_entry, Conference.ref_type_label, "@misc"),
        )

        for _builder, _reference_type, _bibtex_type in cases:
            reference = Mock(spec=ReferenceDTO)
            reference.ref_type = _reference_type

            with self.assertRaises(EntryTypeValueError) as raised:
                _builder(reference, "TestKey")

            self.assertEqual(raised.exception.bibtex_type, _bibtex_type)
            self.assertEqual(raised.exception.reference_type, _reference_type)
            self.assertEqual(
                str(raised.exception),
                f"Cannot build BibTeX {_bibtex_type} from reference type "
                f"{_reference_type!r}",
            )
