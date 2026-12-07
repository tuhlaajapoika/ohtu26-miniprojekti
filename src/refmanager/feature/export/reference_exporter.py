import os
import uuid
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
from refmanager.services.author_names import split_authors, surname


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
        _references = list(references)

        ref_id_to_key: dict[uuid.UUID, str] = {
            reference.ref_id: self.generate_citation_key(reference)
            for reference in _references
        }

        seen_keys: set[str] = set()
        duplicate_keys: set[str] = set()

        # Grab duplicates
        for citation_key in ref_id_to_key.values():
            if citation_key in seen_keys:
                duplicate_keys.add(citation_key)
            seen_keys.add(citation_key)

        # Append a stable title prefix to duplicate keys.
        for reference in _references:
            ref_id = reference.ref_id
            citation_key = ref_id_to_key[ref_id]
            if citation_key in duplicate_keys:
                # select alpha-numeric characters to append
                title_prefix = "".join(
                    character for character in reference.title if character.isalnum()
                )[:6]
                ref_id_to_key[ref_id] = f"{citation_key}-{title_prefix}"

        references_by_key: dict[str, list[ReferenceDTO]] = {}
        for reference in _references:
            citation_key = ref_id_to_key[reference.ref_id]
            references_by_key.setdefault(citation_key, []).append(reference)

        collisions = {
            citation_key: references
            for citation_key, references in references_by_key.items()
            if len(references) > 1
        }

        # Output collision details
        if collisions:
            collision_details = f"{os.linesep}".join(
                f"{citation_key}:{os.linesep}"  # citation key
                + f"{os.linesep}".join(  # reference details
                    f"{os.linesep}id={str(reference.ref_id)!r}{os.linesep}"
                    f"title={reference.title!r}{os.linesep}"
                    f"author={reference.author!r}{os.linesep}"
                    f"year={reference.year}"
                    for reference in references
                )
                for citation_key, references in collisions.items()
            )
            raise ValueError(
                f"BibTeX citation keys still collide after adding title suffixes.{os.linesep}"
                f"{collision_details}"
            )

        # Create Blocks and export
        blocks: list[Block] = [
            self.to_entry(ref, ref_id_to_key[ref.ref_id]) for ref in _references
        ]
        entrypoint.write_file(destination, Library(blocks=blocks))

    def to_entry(
        self, reference: ReferenceDTO, citation_key: str | None = None
    ) -> Entry:
        """Convert one article DTO into a BibTeX entry."""
        try:
            builder = self._builders[reference.ref_type]
        except KeyError:
            raise ValueError(
                f"Unsupported reference type: {reference.ref_type}"
            ) from None
        if citation_key is None:
            citation_key = self.generate_citation_key(reference)
        return builder(reference, citation_key)

    @staticmethod
    def generate_citation_key(reference: ReferenceDTO | None) -> str:
        """Create a unique citation key from the reference's data.

        Matches the author's whole surname following with year.
        With multiple authors the first letter of surnames are selected.
        """
        if reference is None or reference.ref_id is None:
            raise ValueError("Cannot export a reference without a saved reference id")

        surnames = [surname(author) for author in split_authors(reference.author)]

        key_name = (
            surnames[0]
            if len(surnames) == 1
            else "".join(surname[0].upper() for surname in surnames)
        )

        return f"{key_name}{reference.year}"
