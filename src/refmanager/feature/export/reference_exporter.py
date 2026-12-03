from collections.abc import Iterable
from typing import Protocol, TextIO

from bibtexparser import entrypoint
from bibtexparser.library import Library
from bibtexparser.model import Block, Entry

from refmanager.feature.export.bibtex import entry_builders
from refmanager.models.reference import (
    Article,
    Book,
    Conference,
    Reference,
    Thesis,
    Website,
)
from refmanager.models.reference_dto import ReferenceDTO


class ReferenceExporter(Protocol):  # pylint: disable=too-few-public-methods
    """Interface for serializing references to an output format."""

    def export(self, references: Iterable[ReferenceDTO], destination: TextIO) -> None:
        """Serialize references into the provided text destination."""


class BibtexReferenceExporter(ReferenceExporter):
    """Serialize article references as BibTeX entries."""

    def __init__(self) -> None:
        self._builders = {
            Article.ref_type_label: entry_builders.build_article_entry,
            Book.ref_type_label: entry_builders.build_book_entry,
            Conference.ref_type_label: entry_builders.build_conference_entry,
            Reference.ref_type_label: entry_builders.build_misc_entry,
            Thesis.ref_type_label: entry_builders.build_thesis_entry,
            Website.ref_type_label: entry_builders.build_website_entry,
        }

    def export(self, references: Iterable[ReferenceDTO], destination: TextIO) -> None:
        blocks: list[Block] = [self.to_entry(reference) for reference in references]
        entrypoint.write_file(destination, Library(blocks=blocks))

    def to_entry(self, reference: ReferenceDTO) -> Entry:
        """Convert one article DTO into a BibTeX entry."""
        try:
            builder = self._builders[reference.ref_type]
        except KeyError:
            raise ValueError(
                f"Unsupported reference type: {reference.ref_type}"
            ) from None
        return builder(reference)
