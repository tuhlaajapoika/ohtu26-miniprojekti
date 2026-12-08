import unittest

from refmanager.feature.doi.doi_utils import is_valid_doi, normalize_doi


class TestDoiUtils(unittest.TestCase):
    def test_normalize_removes_url_prefix_and_lowercases(self):
        self.assertEqual(
            normalize_doi(" https://doi.org/10.1145/ABC.123 "), "10.1145/abc.123"
        )
        self.assertEqual(normalize_doi("doi:10.1145/abc"), "10.1145/abc")

    def test_valid_doi_is_accepted(self):
        self.assertTrue(is_valid_doi("10.1145/361011.361061"))

    def test_invalid_dois_are_rejected(self):
        for value in ("", "abc", "10.12/x", "11.1234/x", "10.1234/"):
            self.assertFalse(is_valid_doi(value), value)
