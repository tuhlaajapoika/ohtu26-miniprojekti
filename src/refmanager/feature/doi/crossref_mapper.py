import uuid

from refmanager.models.reference import (
    Article,
    Book,
    Conference,
    Reference,
    Thesis,
    Website,
)
from refmanager.models.reference_dto import ReferenceDTO


def crossref_to_dto(metadata: dict) -> ReferenceDTO:
    """Convert Crossref metadata into a ReferenceDTO"""

    title = (metadata.get("title") or [""])[0]

    authors = []
    for author in metadata.get("author", []):
        given = author.get("given", "")
        family = author.get("family", "")
        name = author.get("name") or f"{given} {family}".strip()
        authors.append(name)

    author = " and ".join(authors)
    year = metadata.get("published", {}).get("date-parts", [[0]])[0][0]
    doi = metadata.get("DOI", "")
    source_type = metadata.get("type", "")

    details = {
        "ref_id": uuid.uuid7(),
        "title": title,
        "author": author,
        "year": year,
        "doi": doi,
    }

    if source_type == "journal-article":
        return ReferenceDTO(
            ref_type=Article.ref_type_label,
            journal=(metadata.get("container-title") or [""])[0],
            volume=metadata.get("volume", ""),
            issue=metadata.get("issue", ""),
            pages=metadata.get("page", ""),
            **details,
        )

    if source_type in ("book", "monograph", "edited-book", "reference-book"):
        return ReferenceDTO(
            ref_type=Book.ref_type_label,
            publisher=metadata.get("publisher", ""),
            **details,
        )

    if source_type in ("proceedings-article", "proceedings"):
        return ReferenceDTO(
            ref_type=Conference.ref_type_label,
            proceedings=(metadata.get("container-title") or [""])[0],
            **details,
        )

    if source_type == "dissertation":
        institutions = metadata.get("institution") or [{}]
        return ReferenceDTO(
            ref_type=Thesis.ref_type_label,
            institution=institutions[0].get("name", ""),
            thesis_type=metadata.get("degree", ""),
            **details,
        )

    if source_type == "web-content":
        return ReferenceDTO(
            ref_type=Website.ref_type_label,
            url=metadata.get("URL", ""),
            **details,
        )

    return ReferenceDTO(
        ref_type=Reference.ref_type_label,
        **details,
    )
