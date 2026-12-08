import re

DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$")
DOI_PREFIXES = (
    "https://doi.org/",
    "http://doi.org/",
    "https://dx.doi.org/",
    "http://dx.doi.org/",
    "doi:",
)


def normalize_doi(raw: str) -> str:
    """Return a bare lower-case DOI, e.g. 'https://doi.org/10.1/ABC' -> '10.1/abc'."""
    doi = raw.strip()
    for prefix in DOI_PREFIXES:
        if doi.lower().startswith(prefix):
            doi = doi[len(prefix) :]
            break
    return doi.strip().lower()


def is_valid_doi(doi: str) -> bool:
    """Check that a normalized DOI looks like 10.<registrant>/<suffix>."""
    return bool(DOI_PATTERN.match(doi))
