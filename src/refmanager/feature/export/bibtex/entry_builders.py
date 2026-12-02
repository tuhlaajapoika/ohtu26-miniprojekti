import re

from bibtexparser.model import Entry, Field

from refmanager.models.reference import (
    Article,
    Book,
    Conference,
    Reference,
    Thesis,
    Website,
)
from refmanager.models.reference_dto import ReferenceDTO


class EntryTypeValueError(ValueError):
    """Inappropriate entry_type parameter value for BibTex Entry object"""

    def __init__(self, bibtex_type: str, reference_type: str) -> None:
        self.bibtex_type = bibtex_type
        self.reference_type = reference_type
        super().__init__(
            f"Cannot build BibTeX {bibtex_type} from reference type {reference_type!r}"
        )


@staticmethod
def build_article_entry(reference: ReferenceDTO) -> Entry:
    """Convert one article DTO into a BibTeX entry."""
    if reference.ref_type != Article.reference_type:
        raise EntryTypeValueError("@article", reference.ref_type)

    _journal_bib_field = reference.journal

    fields = [
        Field("author", format_author_field(reference.author)),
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
        key=entry_key(reference),
        fields=fields,
    )


@staticmethod
def build_book_entry(reference: ReferenceDTO) -> Entry:
    """Convert one book DTO into a BibTeX entry."""
    if reference.ref_type != Book.reference_type:
        raise EntryTypeValueError("@book", reference.ref_type)

    _publisher_bib_field = reference.publisher

    fields = [
        Field("author", format_author_field(reference.author)),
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
        key=entry_key(reference),
        fields=fields,
    )


@staticmethod
def build_conference_entry(reference: ReferenceDTO) -> Entry:
    """Convert one conference DTO into a BibTeX entry."""
    if reference.ref_type != Conference.reference_type:
        raise EntryTypeValueError("@inproceedings", reference.ref_type)

    # BibTex uses booktitle instead of proceedings or journal.
    _booktitle_bib_field = reference.proceedings

    fields = [
        Field("author", format_author_field(reference.author)),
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
        key=entry_key(reference),
        fields=fields,
    )


@staticmethod
def build_thesis_entry(reference: ReferenceDTO) -> Entry:
    """Convert one thesis DTO into a BibTeX entry."""
    if reference.ref_type != Thesis.reference_type:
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
        Field("author", format_author_field(reference.author)),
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
        key=entry_key(reference),
        fields=fields,
    )


@staticmethod
def build_website_entry(reference: ReferenceDTO) -> Entry:
    """Convert one website DTO into a BibTeX entry."""
    if reference.ref_type != Website.reference_type:
        raise EntryTypeValueError("@misc", reference.ref_type)

    # BibTex does not have "url".
    _howpublished_bib_format = rf"\url{{{reference.url}}}"

    fields = [
        Field("author", format_author_field(reference.author)),
        Field("title", format_title_field(reference.title)),
        Field("howpublished", _howpublished_bib_format),
        Field("year", format_year_field(str(reference.year))),
    ]
    if reference.accessed_on:
        fields.append(Field("note", f"Accessed: {reference.accessed_on}"))
    return Entry(
        entry_type="misc",
        key=entry_key(reference),
        fields=fields,
    )


@staticmethod
def build_misc_entry(reference: ReferenceDTO) -> Entry:
    """Convert one generic reference DTO into a BibTeX entry."""
    if reference.ref_type != Reference.reference_type:
        raise EntryTypeValueError("@misc", reference.ref_type)

    # BibTex uses booktitle, not proceedings or journal.
    _booktitle_in_bib_format = reference.proceedings

    fields = [
        Field("author", format_author_field(reference.author)),
        Field("title", format_title_field(reference.title)),
        Field("year", format_year_field(str(reference.year))),
    ]
    return Entry(
        entry_type="misc",
        key=entry_key(reference),
        fields=fields,
    )


@staticmethod
def format_author_field(author: str) -> str:
    """Format author field as required by BibTex"""
    # see: Protecting capital letters
    return author


def format_title_field(title: str) -> str:
    """Format title field as required by BibTex"""
    # see: Protecting capital letters
    return title


def format_year_field(year: str) -> str:
    """Format year field as required by BibTex"""
    return year


@staticmethod
def entry_key(reference: ReferenceDTO | None) -> str:
    """Create a unique provisional key from the reference's data.

    Matches the author's whole surname following with year.
    With multiple authors the first letter of surnames are selected.
    """
    if reference is None or reference.ref_id is None:
        raise ValueError("Cannot export a reference without a saved reference id")
    # Use ID when a key collision happens?
    # Select the first four characters of the id.
    # id_snip = reference.ref_id.hex[:4] # -{id_snip}

    # splitting
    authors = [
        author.strip()
        for author in re.split(
            r"\s*(?:&|\band\b)\s*", reference.author, flags=re.IGNORECASE
        )
        if author.strip()
    ]

    surnames = []
    for author in authors:
        surname = author.split(",", maxsplit=1)[0].strip()
        if "," not in author:
            surname = author.split(maxsplit=1)[0]
        surnames.append(surname)

    key_name = (
        surnames[0]
        if len(surnames) == 1
        else "".join(surname[0].upper() for surname in surnames)
    )

    return f"{key_name}{reference.year}"
