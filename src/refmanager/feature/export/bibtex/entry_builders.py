import re

from bibtexparser.model import Entry, Field

from refmanager.feature.export.bibtex.field_formatters import (
    format_author_field,
    format_bibtex_field,
    format_pages_field,
    format_year_field,
)
from refmanager.models.reference import (
    Article,
    Book,
    Conference,
    Reference,
    Thesis,
    Website,
)
from refmanager.models.reference_dto import ReferenceDTO

_PHD_THESIS_PATTERN = re.compile(
    r"ph\.?\s*d\.?|habilitation|doct|toht|dissertation|väit", re.IGNORECASE
)
_BACHELOR_THESIS_PATTERN = re.compile(
    r"bachelor|kand|ammattikorkeakoul|(?<!\w)amk(?!\w)", re.IGNORECASE
)
_MASTERS_THESIS_PATTERN = re.compile(
    r"master|maister|gradu|diplom|licen[ct]iat|lisensiaat", re.IGNORECASE
)


class EntryTypeValueError(ValueError):
    """Inappropriate entry_type parameter value for BibTex Entry object"""

    def __init__(self, bibtex_type: str, reference_type: str) -> None:
        self.bibtex_type = bibtex_type
        self.reference_type = reference_type
        super().__init__(
            f"Cannot build BibTeX {bibtex_type} from reference type {reference_type!r}"
        )


@staticmethod
def _field(name: str, value: str) -> Field:
    return Field(name, format_bibtex_field(value))


@staticmethod
def build_article_entry(reference: ReferenceDTO, citation_key: str) -> Entry:
    """Convert an article reference into a BibTeX entry."""
    if reference.ref_type != Article.ref_type_label:
        raise EntryTypeValueError("@article", reference.ref_type)

    _journal_bib_field = reference.journal

    fields = [
        _field("author", format_author_field(reference.author, reference.author_type)),
        _field("title", reference.title),
        _field("journal", _journal_bib_field),
        _field("year", format_year_field(str(reference.year))),
    ]
    optional_fields = (
        ("volume", reference.volume),
        ("number", reference.issue),  # BibTex uses number instead of issue
        ("pages", format_pages_field(reference.pages)),
    )
    fields.extend(
        _field(field_name, value) for field_name, value in optional_fields if value
    )
    return Entry(
        entry_type="article",
        key=citation_key,
        fields=fields,
    )


@staticmethod
def build_book_entry(reference: ReferenceDTO, citation_key: str) -> Entry:
    """Convert a book reference into a BibTeX entry."""
    if reference.ref_type != Book.ref_type_label:
        raise EntryTypeValueError("@book", reference.ref_type)

    _publisher_bib_field = reference.publisher

    fields = [
        _field("author", format_author_field(reference.author, reference.author_type)),
        _field("title", reference.title),
        _field("publisher", _publisher_bib_field),
        _field("year", format_year_field(str(reference.year))),
    ]
    # optional fields in bibtex:
    #    series
    #    address
    #    edition
    #    isbn
    return Entry(
        entry_type="book",
        key=citation_key,
        fields=fields,
    )


@staticmethod
def build_conference_entry(reference: ReferenceDTO, citation_key: str) -> Entry:
    """Convert a conference reference into a BibTeX entry."""
    if reference.ref_type != Conference.ref_type_label:
        raise EntryTypeValueError("@inproceedings", reference.ref_type)

    # BibTex uses booktitle instead of proceedings or journal.
    _booktitle_bib_field = reference.proceedings

    fields = [
        _field("author", format_author_field(reference.author, reference.author_type)),
        _field("title", reference.title),
        _field("booktitle", _booktitle_bib_field),
        _field("year", format_year_field(str(reference.year))),
    ]
    # optional fields in bibtex:
    #   volume # or number as a key within a series
    #   series
    #   pages
    #   address
    #   month
    #   organization
    #   publisher
    #   note
    return Entry(
        entry_type="inproceedings",
        key=citation_key,
        fields=fields,
    )


@staticmethod
def build_thesis_entry(reference: ReferenceDTO, citation_key: str) -> Entry:
    """Convert a thesis reference into a BibTeX entry."""
    if reference.ref_type != Thesis.ref_type_label:
        raise EntryTypeValueError("@phdthesis OR @mastersthesis", reference.ref_type)

    _entry_type = "mastersthesis"
    _type_bib_format = None
    thesis_type = reference.thesis_type.strip()
    if _PHD_THESIS_PATTERN.search(thesis_type):
        _entry_type = "phdthesis"
        _type_bib_format = (
            "Habilitation thesis"
            if re.search(r"habilitation", thesis_type, re.IGNORECASE)
            else "{PhD} dissertation"
        )
    elif _BACHELOR_THESIS_PATTERN.search(thesis_type):
        _type_bib_format = "Bachelor's thesis"
    elif _MASTERS_THESIS_PATTERN.search(thesis_type):
        _type_bib_format = thesis_type

    # BibTex uses school instead of institution
    _school_bib_format = reference.institution

    fields = [
        _field("author", format_author_field(reference.author, reference.author_type)),
        _field("title", reference.title),
        _field("school", _school_bib_format),
        _field("year", format_year_field(str(reference.year))),
    ]
    if _type_bib_format:
        fields.append(_field("type", _type_bib_format))
    # optional fields in bibtex:
    #   address
    #   month
    #   note
    return Entry(
        entry_type=_entry_type,
        key=citation_key,
        fields=fields,
    )


@staticmethod
def build_website_entry(reference: ReferenceDTO, citation_key: str) -> Entry:
    """Convert a website reference into a BibTeX entry."""
    if reference.ref_type != Website.ref_type_label:
        raise EntryTypeValueError("@misc", reference.ref_type)

    # BibTex does not have "url".
    _howpublished_bib_format = rf"\url{{{reference.url}}}"

    fields = [
        _field("author", format_author_field(reference.author, reference.author_type)),
        _field("title", reference.title),
        _field("howpublished", _howpublished_bib_format),
        _field("year", format_year_field(str(reference.year))),
    ]
    if reference.accessed_on:
        fields.append(_field("note", f"Accessed: {reference.accessed_on}"))
    return Entry(
        entry_type="misc",
        key=citation_key,
        fields=fields,
    )


@staticmethod
def build_misc_entry(reference: ReferenceDTO, citation_key: str) -> Entry:
    """Convert a generic reference into a BibTeX entry."""
    if reference.ref_type != Reference.ref_type_label:
        raise EntryTypeValueError("@misc", reference.ref_type)

    fields = [
        _field("author", format_author_field(reference.author, reference.author_type)),
        _field("title", reference.title),
        _field("year", format_year_field(str(reference.year))),
    ]
    return Entry(
        entry_type="misc",
        key=citation_key,
        fields=fields,
    )
