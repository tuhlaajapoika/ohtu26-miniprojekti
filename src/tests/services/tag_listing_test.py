import unittest
import uuid

from refmanager.services.tag_listing import collect_tag_counts, list_tags
from tests.fake import FakeIO, FakeRepository, make_fake_ref


class TestTagListing(unittest.TestCase):
    def test_counts_tags_case_insensitively_and_sorts_them(self):
        references = [
            make_fake_ref(uuid.uuid7(), tags="koodi,Ohjelmointi"),
            make_fake_ref(uuid.uuid7(), tags="ohjelmointi, ketterä"),
            make_fake_ref(uuid.uuid7(), tags=""),
        ]

        counts = collect_tag_counts(references)

        self.assertEqual(counts, {"ketterä": 1, "koodi": 1, "Ohjelmointi": 2})

    def test_same_tag_twice_in_one_reference_is_counted_once(self):
        references = [make_fake_ref(uuid.uuid7(), tags="koodi,Koodi")]

        self.assertEqual(collect_tag_counts(references), {"koodi": 1})

    def test_list_tags_prints_every_tag_with_its_count(self):
        repository = FakeRepository(
            [
                make_fake_ref(uuid.uuid7(), tags="koodi,ohjelmointi"),
                make_fake_ref(uuid.uuid7(), tags="koodi"),
            ]
        )
        io = FakeIO([])

        list_tags(repository, io)

        self.assertEqual(
            io.outputs, ["Tallennetut tagit:", "koodi (2)", "ohjelmointi (1)"]
        )

    def test_list_tags_tells_when_there_are_no_tags(self):
        io = FakeIO([])

        list_tags(FakeRepository([make_fake_ref(uuid.uuid7())]), io)

        self.assertEqual(io.outputs, ["Ei tageja."])
