import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from refmanager.exceptions import DoiNotFoundError, DoiServiceError
from refmanager.feature.doi.crossref_client import CrossrefClient

URLOPEN = "refmanager.feature.doi.crossref_client.urlopen"
DOI = "10.1145/361011.361061"


def _http_error(code):
    return HTTPError(url="https://example.org", code=code, msg="", hdrs=None, fp=None)


class TestCrossrefClient(unittest.TestCase):
    def setUp(self):
        self.client = CrossrefClient(base_url="https://example.org/works/", timeout=5)

    def _answer_with(self, mock_urlopen, body: bytes):
        mock_urlopen.return_value.__enter__.return_value = BytesIO(body)

    @patch(URLOPEN)
    def test_fetch_returns_message_part(self, mock_urlopen):
        message = {"type": "journal-article", "title": ["The UNIX time-sharing system"]}
        self._answer_with(mock_urlopen, json.dumps({"message": message}).encode())

        self.assertEqual(self.client.fetch(DOI), message)

    @patch(URLOPEN)
    def test_fetch_requests_doi_url_with_headers_and_timeout(self, mock_urlopen):
        self._answer_with(mock_urlopen, b'{"message": {}}')

        self.client.fetch(DOI)

        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, f"https://example.org/works/{DOI}")
        self.assertIn("refmanager", request.get_header("User-agent"))
        self.assertEqual(mock_urlopen.call_args.kwargs["timeout"], 5)

    @patch(URLOPEN)
    def test_fetch_quotes_special_characters_in_doi(self, mock_urlopen):
        self._answer_with(mock_urlopen, b'{"message": {}}')

        self.client.fetch("10.1000/a b<c>")

        request = mock_urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url, "https://example.org/works/10.1000/a%20b%3Cc%3E"
        )

    @patch(URLOPEN, side_effect=_http_error(404))
    def test_fetch_raises_not_found_for_unknown_doi(self, _mock_urlopen):
        with self.assertRaises(DoiNotFoundError) as context:
            self.client.fetch(DOI)
        self.assertIn(DOI, str(context.exception))

    @patch(URLOPEN, side_effect=_http_error(503))
    def test_fetch_raises_service_error_for_other_http_errors(self, _mock_urlopen):
        with self.assertRaises(DoiServiceError):
            self.client.fetch(DOI)

    @patch(URLOPEN, side_effect=URLError("no connection"))
    def test_fetch_raises_service_error_without_connection(self, _mock_urlopen):
        with self.assertRaises(DoiServiceError):
            self.client.fetch(DOI)

    @patch(URLOPEN, side_effect=TimeoutError())
    def test_fetch_raises_service_error_on_timeout(self, _mock_urlopen):
        with self.assertRaises(DoiServiceError):
            self.client.fetch(DOI)

    @patch(URLOPEN)
    def test_fetch_raises_service_error_for_invalid_json(self, mock_urlopen):
        self._answer_with(mock_urlopen, b"<html>not json</html>")

        with self.assertRaises(DoiServiceError):
            self.client.fetch(DOI)

    @patch(URLOPEN)
    def test_fetch_raises_service_error_when_message_is_missing(self, mock_urlopen):
        self._answer_with(mock_urlopen, b'{"status": "ok"}')

        with self.assertRaises(DoiServiceError):
            self.client.fetch(DOI)
