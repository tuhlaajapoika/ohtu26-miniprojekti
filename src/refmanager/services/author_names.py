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


def display_name(author: str) -> str:
    """Return the author name in "Firstname Lastname" order."""
    author = author.strip()
    if "," not in author:
        return author
    last, first = (part.strip() for part in author.split(",", maxsplit=1))
    return f"{first} {last}" if first else last


def format_author_list(author_text: str) -> str:
    """Return authors as readable text"""
    authors = [display_name(author) for author in split_authors(author_text)]
    if len(authors) <= 1:
        return "".join(authors)
    if len(authors) == 2:
        return f"{authors[0]} and {authors[1]}"
    return ", ".join(authors[:-1]) + ", and " + authors[-1]
