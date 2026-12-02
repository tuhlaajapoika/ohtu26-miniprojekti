from typing import TextIO

from refmanager.feature.export.reference_exporter import (
    BibtexReferenceExporter,
    ReferenceExporter,
)
from refmanager.models.reference_dto import ReferenceDTO


class ReferenceExportService:  # pylint: disable=too-few-public-methods
    """Select references for export and delegate format serialization.

    Defaults to exporting in BibTex format.
    """

    def __init__(
        self, io, repository, exporter: ReferenceExporter | None = None
    ) -> None:
        self.io = io
        self.repository = repository
        self.exporter = exporter or BibtexReferenceExporter()

    def export(
        self,
        destination: TextIO,
        tags: list[str] | None = None,
    ) -> int:
        """Export all references or the ones containing a tag

        Args:
            destination (TextIO): typed destination, for eg. a path or a string
            tags (list[str] | None, optional): tag to match references with. Defaults to None.

        Returns:
            int: the number of the exported references
        """

        requested_tags = {
            tag.strip().casefold()
            for item in tags or []
            for tag in item.split(",")
            if tag.strip()
        }
        references: list[ReferenceDTO] = []
        for reference in self.repository.find_all():
            reference_tags = {
                tag.strip().casefold()
                for tag in reference.tags.split(",")
                if tag.strip()
            }
            if not requested_tags or requested_tags.intersection(reference_tags):
                references.append(reference)
        self.exporter.export(references, destination)
        return len(references)
