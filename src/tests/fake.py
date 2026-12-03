from refmanager.models.reference import Book
from refmanager.models.reference_dto import ReferenceDTO


@staticmethod
def make_fake_ref(ref_id, **fields) -> ReferenceDTO:
    """Creates a test reference object, defaults to book.

    Any value can be overridden by passing them as parameters.

    Args:
        ref_id: ID for the reference

    Returns:
        ReferenceDTO object
    """
    values = {
        "ref_id": ref_id,
        "ref_type": Book.ref_type_label,
        "title": "Test reference",
        "author": "Test author",
        "year": 2026,
        "publisher": "Test Publisher",
    }
    values.update(fields)
    return ReferenceDTO(**values)


class FakeRepository:
    """Korvaa oikean tietokannan testeissä."""

    def __init__(self, references):
        self.references = list(references)
        self.saved = []
        self.delete_ids = []

    def find_all(self):
        return list(self.references)

    def delete(self, ref_id):
        self.delete_ids.append(ref_id)
        self.references = [
            reference for reference in self.references if reference.ref_id != ref_id
        ]

    def save(self, dto: ReferenceDTO):
        self.saved.append(dto)
        for index, existing in enumerate(self.references):
            if existing.ref_id == dto.ref_id:
                self.references[index] = dto
                return dto.ref_id
        self.references.append(dto)
        return dto.ref_id


class FakeIO:
    """Korvaa käyttäjän syötteet ja ohjelman tulosteet testeissä."""

    def __init__(self, inputs):
        self.inputs = list(inputs)
        self.outputs = []

    def read(self, prompt):
        del prompt
        return self.inputs.pop(0)

    def write(self, text):
        self.outputs.append(text)
