import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from refmanager.exceptions import DoiNotFoundError, DoiServiceError

CROSSREF_API_URL = "https://api.crossref.org/works/"
USER_AGENT = "refmanager/0.1 (Ohjelmistotuotanto miniprojekti)"
DEFAULT_TIMEOUT = 10  # seconds


class CrossrefClient:  # pylint: disable=too-few-public-methods
    """Fetches the metadata of a work from Crossref by its DOI."""

    def __init__(self, base_url=CROSSREF_API_URL, timeout=DEFAULT_TIMEOUT):
        self._base_url = base_url
        self._timeout = timeout

    def fetch(self, doi: str) -> dict:
        """Return the 'message' part of Crossref's answer for the given DOI.

        Raises:
            DoiNotFoundError: Crossref has no work with this DOI.
            DoiServiceError: Crossref cannot be reached or its answer is invalid.
        """
        request = Request(
            self._base_url + quote(doi, safe="/"),
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )
        try:
            with urlopen(request, timeout=self._timeout) as response:
                data = json.load(response)
        except HTTPError as error:
            if error.code == 404:
                raise DoiNotFoundError(
                    f"DOI-tunnisteella {doi} ei löytynyt viitettä."
                ) from error
            raise DoiServiceError(
                f"DOI-palvelu vastasi virheellä (HTTP {error.code})."
            ) from error
        except (URLError, TimeoutError) as error:
            raise DoiServiceError(
                "DOI-palveluun ei saatu yhteyttä. Tarkista verkkoyhteys."
            ) from error
        except json.JSONDecodeError as error:
            raise DoiServiceError("DOI-palvelun vastausta ei voitu lukea.") from error

        if not isinstance(data, dict) or "message" not in data:
            raise DoiServiceError("DOI-palvelun vastaus oli odottamattomassa muodossa.")
        return data["message"]
