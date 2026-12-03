from dataclasses import dataclass
from typing import ClassVar

AUTHOR_TYPE_PERSON = "person"
AUTHOR_TYPE_ORGANIZATION = "organization"


@dataclass
class Reference:
    """
    Shared data for a reference.

    Includes mandatory fields for the DTO.
    """

    title: str
    author: str
    year: int
    tags: str = ""
    doi: str = ""
    author_type: str = AUTHOR_TYPE_PERSON

    ref_type_label: ClassVar[str] = "Muu"


@dataclass
class Article(Reference):
    """An article reference."""

    ref_type_label: ClassVar[str] = "Artikkeli"

    journal: str = ""
    volume: str = ""
    issue: str = ""
    pages: str = ""


@dataclass
class Book(Reference):
    """A book reference."""

    ref_type_label: ClassVar[str] = "Kirja"

    publisher: str = ""


@dataclass
class Conference(Reference):
    """A conference publication reference."""

    ref_type_label: ClassVar[str] = "Konferenssijulkaisu"

    proceedings: str = ""


@dataclass
class Thesis(Reference):
    """A thesis reference."""

    ref_type_label: ClassVar[str] = "Opinnäytetyö tai väitöskirja"

    institution: str = ""
    thesis_type: str = ""


@dataclass
class Website(Reference):
    """A website reference."""

    ref_type_label: ClassVar[str] = "Verkkosivu"

    url: str = ""
    accessed_on: str = ""
