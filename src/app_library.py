import os
import shutil
import tempfile

from refmanager.app import App
from refmanager.config import DATABASE_FILE_TESTS
from refmanager.db.sqlite_reference_repository import SqliteReferenceRepository
from stub_io import StubIO


class AppLibrary:
    """Test class for Robot Framework tests.

    The repository is empty, not prepopulated with any data.

    Robot Framework specific: lazy-loading dependencies, by checking None valued
    variables and setting them to None in close(), so that temporary directories
    are removed between test runs.
    """

    _DEFAULT_EXPORT_FILE = "references_test.bib"
    ROBOT_LIBRARY_SCOPE = "TEST"

    def __init__(self, _db_file=DATABASE_FILE_TESTS):
        self._db_file = _db_file
        self._temp_dir: str | None = None
        self._io = StubIO()
        self._repository: SqliteReferenceRepository | None = None
        self._app: App | None = None

    def input(self, value):
        self._io.add_input(value)

    def output_should_contain(self, value):
        outputs = self._io.outputs
        if not value in outputs:
            raise AssertionError(
                f'Output "{value}" is not in {outputs!s}'  # conversion flag str(outputs)
            )

    def run_command(
        self,
        command: str | None = None,
        export_path: str = _DEFAULT_EXPORT_FILE,
        filters: dict | None = None,
        tags: list[str] | None = None,
    ):
        self._get_app().run(
            command=command,
            export_path=self.get_export_path(export_path),
            filters=filters,
            tags=tags,
        )

    def outputs(self):
        return self._io.outputs

    def get_export_path(self, export_path: str = _DEFAULT_EXPORT_FILE):
        return os.path.join(self._get_temp_dir(), os.path.basename(export_path))

    def _get_app(self) -> App:
        if self._app is None:
            db_file = os.path.join(self._get_temp_dir(), self._db_file)
            self._repository = SqliteReferenceRepository(db_file, warm_up=False)
            self._app = App(ref_repository=self._repository, io=self._io)
        return self._app

    def _get_temp_dir(self) -> str:
        if self._temp_dir is None:
            self._temp_dir = tempfile.mkdtemp()
        return self._temp_dir

    def close(self):
        try:
            if self._repository is not None:
                self._repository.close()
        finally:
            if self._temp_dir is not None:
                shutil.rmtree(self._temp_dir)
            self._repository = None
            self._app = None
            self._temp_dir = None

    # def create_reference(self, title, author, year):
    #  self._reference_service.create(title, author, year)
