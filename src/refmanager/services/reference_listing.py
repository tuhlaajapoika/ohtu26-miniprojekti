"""Listing of saved references."""

from refmanager.services.author_names import first_author_surname
from refmanager.services.reference_dto_formatter import format_reference_dto

NO_REFERENCES_MESSAGE = (
    "Ei tallennettuja viitteitä. Lisää viite komennolla: refmanager new"
)
NO_MATCHES_MESSAGE = "Hakuehtoja vastaavia viitteitä ei löytynyt."


def sort_references(references):
    """Return references sorted by the first author's surname, year and title."""
    return sorted(
        references,
        key=lambda ref: (
            first_author_surname(ref.author).lower(),
            ref.author.lower(),
            ref.year,
            ref.title.lower(),
        ),
    )


def list_references(repository, io, formatter=format_reference_dto, filters=None):
    """Write references to io in sorted order, one per line.
    If filters are given, only matching references are written. + error handling.
    """
    references = repository.find_all()
    if not references:
        io.write(NO_REFERENCES_MESSAGE)
        return
    if filters:
        references = filter_references(references, **filters)
        if not references:
            io.write(NO_MATCHES_MESSAGE)
            return
    for ref in sort_references(references):
        io.write(formatter(ref))


def _blank_to_none(text):
    """Return None for empty text"""
    if text is None or not text.strip():
        return None
    return text.strip()


def _matches_publication(ref, publication):
    """Return True if publication is found in any publication field."""
    fields = (ref.journal, ref.proceedings, ref.publisher, ref.institution)
    search = publication.lower()
    return any(search in (field or "").lower() for field in fields)


def _tag_set(tags_text):
    return {tag.strip().lower() for tag in (tags_text or "").split(",") if tag.strip()}


def _matches_tags(ref, tags):
    """Return True if the reference has any tag in the given set."""
    return bool(tags & _tag_set(ref.tags))


def filter_references(  # pylint: disable=too-many-arguments
    references, *, author=None, year=None, publication=None, title=None, tags=None
):
    """Return references matching all given filters.
    Author, title and publication are case-insensitive partial matches, year
    is an exact match. A filter that is None or blank is not applied.
    """
    author = _blank_to_none(author)
    title = _blank_to_none(title)
    publication = _blank_to_none(publication)
    wanted_tags = _tag_set(",".join(tags or []))
    result = []
    for ref in references:
        if author is not None and author.lower() not in ref.author.lower():
            continue
        if title is not None and title.lower() not in ref.title.lower():
            continue
        if year is not None and ref.year != year:
            continue
        if publication is not None and not _matches_publication(ref, publication):
            continue
        if wanted_tags and not _matches_tags(ref, wanted_tags):
            continue
        result.append(ref)
    return result
