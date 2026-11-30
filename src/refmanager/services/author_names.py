import re

# Authors are separated with "and" (BibTeX style) or "&".
_AUTHOR_SEPARATOR = re.compile(r"\s+and\s+|\s*&\s*", re.IGNORECASE)


def split_authors(author_text: str) -> list[str]:
    """Return the individual author names in the given author text."""
    return [
        author.strip()
        for author in _AUTHOR_SEPARATOR.split(author_text or "")
        if author.strip()
    ]


def surname(author: str) -> str:
    """Return the surname of one author."""
    author = author.strip()
    if not author:
        return ""
    if "," in author:
        return author.split(",", maxsplit=1)[0].strip()
    return author.split()[-1]


def first_author_surname(author_text: str) -> str:
    """Return the surname of the first author, or "" for empty."""
    authors = split_authors(author_text)
    return surname(authors[0]) if authors else ""
