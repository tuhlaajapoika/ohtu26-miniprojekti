from refmanager.config import DEFAULT_EXPORT_FILE
from refmanager.services.reference_runner import ReferenceRunner


class App:  # pylint: disable=too-few-public-methods
    """Application entry point that delegates commands to ReferenceRunner."""

    def __init__(self, ref_repository, io):
        self.repository = ref_repository
        self.io = io
        self.runner = ReferenceRunner(ref_repository, io)

    def run(
        self,
        command,
        export_path: str = DEFAULT_EXPORT_FILE,
        filters=None,
        tags=None,
    ):
        """Starts the service"""
        self.runner.run(
            command,
            export_path=export_path,
            filters=filters,
            tags=tags,
        )
