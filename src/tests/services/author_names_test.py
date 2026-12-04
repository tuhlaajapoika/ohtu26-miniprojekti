import unittest

from refmanager.services.author_names import (
    display_name_order,
    first_author_surname,
    format_author_list,
    split_authors,
    surname,
)


class TestSplitAuthors(unittest.TestCase):
    def test_single_author(self):
        self.assertEqual(split_authors("Robert Martin"), ["Robert Martin"])

    def test_authors_separated_with_and(self):
        self.assertEqual(
            split_authors("Allan Collins and John Seely Brown and Ann Holum"),
            ["Allan Collins", "John Seely Brown", "Ann Holum"],
        )

    def test_authors_separated_with_ampersand(self):
        self.assertEqual(
            split_authors("Arto Vihavainen & Matti Paksula"),
            ["Arto Vihavainen", "Matti Paksula"],
        )

    def test_and_inside_a_name_does_not_split(self):
        self.assertEqual(split_authors("Alexander Anderson"), ["Alexander Anderson"])

    def test_empty_text_gives_no_authors(self):
        self.assertEqual(split_authors(""), [])


class TestSurname(unittest.TestCase):
    def test_firstname_lastname(self):
        self.assertEqual(surname("John Seely Brown"), "Brown")

    def test_lastname_comma_firstname(self):
        self.assertEqual(surname("Collins, Allan"), "Collins")

    def test_single_word_name(self):
        self.assertEqual(surname("Martin"), "Martin")


class TestFirstAuthorSurname(unittest.TestCase):
    def test_uses_first_of_many_authors(self):
        self.assertEqual(
            first_author_surname("Arto Vihavainen and Matti Paksula"), "Vihavainen"
        )

    def test_empty_author(self):
        self.assertEqual(first_author_surname(""), "")


class TestDisplayName(unittest.TestCase):
    def test_firstname_lastname_unchanged(self):
        self.assertEqual(display_name_order("Allan Collins"), "Allan Collins")

    def test_lastname_comma_firstname_is_reordered(self):
        self.assertEqual(display_name_order("Collins, Allan"), "Allan Collins")

    def test_lastname_with_comma_but_no_firstname(self):
        self.assertEqual(display_name_order("Collins,"), "Collins")

    def test_surname_first_reorders_firstname_lastname(self):
        self.assertEqual(
            display_name_order("Arto Vihavainen", surname_first=True),
            "Vihavainen, Arto",
        )

    def test_surname_first_keeps_multiple_forenames_together(self):
        self.assertEqual(
            display_name_order("John Seely Brown", surname_first=True),
            "Brown, John Seely",
        )

    def test_surname_first_accepts_comma_separated_name(self):
        self.assertEqual(
            display_name_order("Brown, John Seely", surname_first=True),
            "Brown, John Seely",
        )


class TestFormatAuthorList(unittest.TestCase):
    def test_single_author(self):
        self.assertEqual(format_author_list("Robert Martin"), "Robert Martin")

    def test_two_authors_joined_with_and(self):
        self.assertEqual(
            format_author_list("Arto Vihavainen and Matti Paksula"),
            "Arto Vihavainen and Matti Paksula",
        )

    def test_three_authors_use_commas_and_final_and(self):
        self.assertEqual(
            format_author_list("Allan Collins and John Seely Brown and Ann Holum"),
            "Allan Collins, John Seely Brown, and Ann Holum",
        )

    def test_surname_first_names_are_shown_firstname_first(self):
        self.assertEqual(
            format_author_list("Collins, Allan & Brown, John Seely"),
            "Allan Collins and John Seely Brown",
        )

    def test_surname_first_formats_each_author_for_bibtex(self):
        self.assertEqual(
            format_author_list(
                "Arto Vihavainen and Matti Paksula",
                surname_first=True,
            ),
            "Vihavainen, Arto and Paksula, Matti",
        )

    def test_empty_author_text(self):
        self.assertEqual(format_author_list(""), "")
