
from refmanager.config import DEFAULT_EXPORT_FILE
from refmanager.services.reference_runner import ReferenceRunner


class App:
    """Application entry point that delegates commands to ReferenceRunner."""

    def __init__(self, ref_repository, io):
        self.repository = ref_repository
        self.io = io
        self.runner = ReferenceRunner(ref_repository, io)

    def get_runner(self):
        return self.runner

    def run(
        self,
        command,
        export_path=DEFAULT_EXPORT_FILE,
        filters=None,
        tags=None,
        doi_edit: bool = False,
    ):
        self.runner.run(
            command,
            export_path=export_path,
            filters=filters,
            tags=tags,
            doi_edit=doi_edit,
        )
