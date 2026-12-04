import re

from refmanager.models.reference import (
    AUTHOR_TYPE_ORGANIZATION,
    AUTHOR_TYPE_PERSON,
)
from refmanager.services.author_names import format_author_list

_LATEX_MATH_OR_URL = re.compile(
    r"(?:\\url\{[^{}]*\}|(?<!\\)(\${1,2}).*?(?<!\\)\1)",
    re.DOTALL,
)

_SPECIAL_CHARACTERS = {
    "#": r"\#",
    "$": r"\$",
    "%": r"\%",
    "&": r"\&",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


@staticmethod
def check_capitalisation(field_str: str, in_math: bool = False) -> str:
    """Wrap runs of capital letters in braces."""
    # Match 2+ uppercase letters (including Å, Ä, Ö) unless adjacent to a letter,
    # an existing brace or a backslash; this avoids changing words and LaTeX.
    field_str = re.sub(
        r"(?<![A-Za-zÅÄÖ\\{])([A-ZÅÄÖ]{2,})(?![A-Za-zÅÄÖ}])",
        r"{\1}",
        field_str,
    )
    if in_math:
        # In math, also protect a single uppercase letter not attached to a word,
        # LaTeX command or existing brace.
        field_str = re.sub(
            r"(?<![A-Za-z\\{])([A-ZÅÄÖ])(?![A-Za-z}])",
            r"{\1}",
            field_str,
        )
    return field_str


@staticmethod
def format_author_field(author: str, author_type: str = AUTHOR_TYPE_PERSON) -> str:
    """Format person or organization authors for BibTeX."""
    if author_type == AUTHOR_TYPE_ORGANIZATION:
        return f"{{{author}}}"
    if author_type != AUTHOR_TYPE_PERSON:
        raise ValueError(f"Unsupported author type: {author_type}")
    return format_author_list(author, surname_first=True, oxford_comma=False)


@staticmethod
def format_title_field(title: str) -> str:
    """Format a title for BibTeX."""
    return format_bibtex_field(title)


@staticmethod
def format_year_field(year: str) -> str:
    """Format year field as required by BibTex"""
    return year


@staticmethod
def format_pages_field(pages: str) -> str:
    """Format page ranges using BibTeX's double-dash separator."""
    return re.sub(r"(?<!-)-(?!-)", "--", pages)


@staticmethod
def format_bibtex_field(field_str: str) -> str:
    """Escape plain-text LaTeX specials and protect capital runs."""
    result: list[str] = []
    start = 0
    for match in _LATEX_MATH_OR_URL.finditer(field_str):
        result.append(_format_plain_text(field_str[start : match.start()]))
        delimiter = match.group(1)
        if delimiter is None:
            result.append(match.group())
        else:
            math = match.group()[len(delimiter) : -len(delimiter)]
            result.append(
                delimiter + check_capitalisation(math, in_math=True) + delimiter
            )
        start = match.end()
    result.append(_format_plain_text(field_str[start:]))
    return "".join(result)


@staticmethod
def _format_plain_text(field_str: str) -> str:
    # Match LaTeX special characters unless already escaped with a backslash.
    # See BibTex documentation.
    field_str = re.sub(
        r"(?<!\\)([#\$%&_~^])",
        lambda match: _SPECIAL_CHARACTERS[match.group()],
        field_str,
    )
    # Match a backslash not followed by a character used to start a LaTeX command
    # or escape; replace it so plain-text backslashes remain literal.
    # See BibTex documentation.
    field_str = re.sub(
        r"""\\(?![A-Za-z#\$%&_{}~^\\'"`=.])""",
        lambda _: r"\textbackslash{}",
        field_str,
    )
    return check_capitalisation(field_str)
