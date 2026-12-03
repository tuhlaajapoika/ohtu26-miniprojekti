import uuid
from dataclasses import dataclass

from refmanager.models.reference import AUTHOR_TYPE_PERSON


@dataclass
class ReferenceDTO:  # pylint: disable=too-many-instance-attributes
    """Data transfer object (DTO) for Reference"""

    ref_id: uuid.UUID
    ref_type: str
    title: str
    author: str
    year: int
    publisher: str = ""
    journal: str = ""
    volume: str = ""
    issue: str = ""
    pages: str = ""
    url: str = ""
    accessed_on: str = ""
    proceedings: str = ""
    institution: str = ""
    thesis_type: str = ""
    tags: str = ""
    doi: str = ""
    author_type: str = AUTHOR_TYPE_PERSON
