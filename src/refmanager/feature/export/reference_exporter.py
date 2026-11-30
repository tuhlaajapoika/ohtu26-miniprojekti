import re
from collections.abc import Iterable
from typing import Protocol, TextIO

from bibtexparser import entrypoint
from bibtexparser.library import Library
from bibtexparser.model import Block, Entry, Field

from refmanager.models.reference import Article
from refmanager.models.reference_dto import ReferenceDTO


class ReferenceExporter(Protocol):  # pylint: disable=too-few-public-methods
    """Interface for serializing references to an output format."""

    def export(self, references: Iterable[ReferenceDTO], destination: TextIO) -> None:
        """Serialize references into the provided text destination."""


class BibtexReferenceExporter:
    """Serialize article references as BibTeX entries."""

    def export(self, references: Iterable[ReferenceDTO], destination: TextIO) -> None:
        blocks: list[Block] = [self.to_entry(reference) for reference in references]
        entrypoint.write_file(destination, Library(blocks=blocks))

    @staticmethod
    def to_entry(reference: ReferenceDTO) -> Entry:
        """Convert one article DTO into a BibTeX entry."""
        if reference.ref_type != Article.reference_type:
            raise ValueError(
                f"BibTeX article export does not support type: {reference.ref_type}"
            )

        fields = [
            Field("author", reference.author),
            Field("title", reference.title),
            Field("year", str(reference.year)),
        ]
        optional_fields = (
            ("journal", reference.journal),
            ("volume", reference.volume),
            ("number", reference.issue),
            ("pages", reference.pages),
        )
        fields.extend(
            Field(field_name, value) for field_name, value in optional_fields if value
        )
        return Entry(
            entry_type="article",
            key=BibtexReferenceExporter._entry_key(reference),
            fields=fields,
        )

    @staticmethod
    def _entry_key(reference: ReferenceDTO | None) -> str:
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
