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


def display_name_order(author: str, surname_first: bool = False) -> str:
    """Return the author name in "Forename Surname" order as default, or optionally in reverse.

    Args:
        author (str): full author name
        surname_first (bool, optional): use "Surname, Fore Middle" format. Defaults to False.

    Returns:
        str: author name in selected order
    """
    author = author.strip()
    if surname_first:
        if "," in author:
            last, first = (part.strip() for part in author.split(",", maxsplit=1))
            return f"{last}, {first}" if first else last
        name_parts = author.split()
        if len(name_parts) < 2:
            return author
        return f"{name_parts[-1]}, {' '.join(name_parts[:-1])}"

    if "," not in author:
        return author
    last, first = (part.strip() for part in author.split(",", maxsplit=1))
    return f"{first} {last}" if first else last


def format_author_list(
    author_text: str,
    surname_first: bool = False,
    oxford_comma: bool = True,
) -> str:
    """Return authors in readable form and the requested name order.

    Args:
        author_text (str): string containing author(s)
        surname_first (bool, optional): when True, place surname first. Defaults to False.
        oxford_comma (bool, optional): when True, use Oxford comma. Defaults to True.

    Returns:
        str: formatted author name with proper name separation
    """
    authors = [
        display_name_order(author, surname_first=surname_first)
        for author in split_authors(author_text)
    ]
    if len(authors) <= 1:
        return "".join(authors)
    if not oxford_comma:
        return " and ".join(authors)
    if len(authors) == 2:
        return f"{authors[0]} and {authors[1]}"
    return ", ".join(authors[:-1]) + ", and " + authors[-1]
