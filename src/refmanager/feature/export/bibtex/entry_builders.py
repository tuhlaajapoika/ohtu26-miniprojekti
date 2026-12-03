from bibtexparser.model import Entry, Field

from refmanager.models.reference import (
    AUTHOR_TYPE_ORGANIZATION,
    AUTHOR_TYPE_PERSON,
    Article,
    Book,
    Conference,
    Reference,
    Thesis,
    Website,
)
from refmanager.models.reference_dto import ReferenceDTO
from refmanager.services.author_names import format_author_list


class EntryTypeValueError(ValueError):
    """Inappropriate entry_type parameter value for BibTex Entry object"""

    def __init__(self, bibtex_type: str, reference_type: str) -> None:
        self.bibtex_type = bibtex_type
        self.reference_type = reference_type
        super().__init__(
            f"Cannot build BibTeX {bibtex_type} from reference type {reference_type!r}"
        )


@staticmethod
def build_article_entry(reference: ReferenceDTO, citation_key: str) -> Entry:
    """Convert an article reference into a BibTeX entry."""
    if reference.ref_type != Article.ref_type_label:
        raise EntryTypeValueError("@article", reference.ref_type)

    _journal_bib_field = reference.journal

    fields = [
        Field("author", format_author_field(reference.author, reference.author_type)),
        Field("title", format_title_field(reference.title)),
        Field("journal", _journal_bib_field),
        Field("year", format_year_field(str(reference.year))),
    ]
    optional_fields = (
        ("volume", reference.volume),
        ("number", reference.issue),  # BibTex uses number instead of issue
        ("pages", reference.pages),
    )
    fields.extend(
        Field(field_name, value) for field_name, value in optional_fields if value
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
        Field("author", format_author_field(reference.author, reference.author_type)),
        Field("title", format_title_field(reference.title)),
        Field("publisher", _publisher_bib_field),
        Field("year", format_year_field(str(reference.year))),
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
        Field("author", format_author_field(reference.author, reference.author_type)),
        Field("title", format_title_field(reference.title)),
        Field("booktitle", _booktitle_bib_field),
        Field("year", format_year_field(str(reference.year))),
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

    # regex search reference.thesis_type
    #   - re_phd: "phd|habilitation|(:?doct.*|tohto.*)|(:?dissertation|väitös)"
    #   - re_master: "(?:master.*|maister.*)|.*gradu"
    #   - re_bachelor: "(:?bachelor.*|kandi.*)"
    # if or case statement?
    #
    # Entry type: @phdthesis OR @mastersthesis
    # Bachelor's:
    # @mastersthesis, type = {Bachelor's thesis}
    #
    # Ger. diplom thesis:
    # @mastersthesis, type = {Diplomarbeit}
    #
    # Licenciate:
    # @mastersthesis, type = {Licentiate thesis}
    #
    # PhD:
    # @phdthesis, type = {{PhD} dissertation}
    # @phdthesis, type = {Habilitation thesis}

    _entry_type = "mastersthesis"
    _type_bib_format = None

    # BibTex uses school instead of institution
    _school_bib_format = reference.institution

    fields = [
        Field("author", format_author_field(reference.author, reference.author_type)),
        Field("title", format_title_field(reference.title)),
        Field("school", _school_bib_format),
        Field("year", format_year_field(str(reference.year))),
    ]
    if _type_bib_format:
        fields.append(Field("type", _type_bib_format))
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
        Field("author", format_author_field(reference.author, reference.author_type)),
        Field("title", format_title_field(reference.title)),
        Field("howpublished", _howpublished_bib_format),
        Field("year", format_year_field(str(reference.year))),
    ]
    if reference.accessed_on:
        fields.append(Field("note", f"Accessed: {reference.accessed_on}"))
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

    # BibTex uses booktitle, not proceedings or journal.
    _booktitle_in_bib_format = reference.proceedings

    fields = [
        Field("author", format_author_field(reference.author, reference.author_type)),
        Field("title", format_title_field(reference.title)),
        Field("year", format_year_field(str(reference.year))),
    ]
    return Entry(
        entry_type="misc",
        key=citation_key,
        fields=fields,
    )


@staticmethod
def format_author_field(author: str, author_type: str = AUTHOR_TYPE_PERSON) -> str:
    """Format person or organization authors for BibTeX."""
    if author_type == AUTHOR_TYPE_ORGANIZATION:
        return f"{{{author}}}"
    if author_type != AUTHOR_TYPE_PERSON:
        raise ValueError(f"Unsupported author type: {author_type}")
    return format_author_list(author, surname_first=True)


def format_title_field(title: str) -> str:
    """Format title field as required by BibTex"""
    # see: Protecting capital letters
    return title


def format_year_field(year: str) -> str:
    """Format year field as required by BibTex"""
    return year
