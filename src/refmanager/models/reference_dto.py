import uuid
from dataclasses import dataclass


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
    # Added via database migration, allow to be None
    tags: str | None = ""
