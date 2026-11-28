import re
import sqlite3
from importlib import resources
from importlib.resources.abc import Traversable
from itertools import groupby
from sqlite3 import Connection

from refmanager.io.console_io import ConsoleIO


class DatabaseMigrator:  # pylint: disable=too-few-public-methods
    """Apply numbered SQL migrations to a SQLite connection."""

    def __init__(
        self,
        connection: Connection,
        migration_directory: Traversable | None = None,
        io=ConsoleIO,
    ):
        self._connection = connection
        self._migration_directory = migration_directory or resources.files(
            "refmanager.db"
        ).joinpath("migrations")
        self.io = io

    def migrate(self) -> None:
        """Apply each migration newer than the database's user_version."""
        current_version = self._connection.execute("PRAGMA user_version").fetchone()[0]

        migrations = sorted(
            (
                migration
                for migration in self._migration_directory.iterdir()
                if migration.is_file() and migration.name.endswith(".sql")
            ),
            key=self._migration_version,
        )

        # Grouping in case files have the same numbering: 0001-file1.sql, 0001-file2.sql
        for version, version_migrations in groupby(
            migrations, key=self._migration_version
        ):
            version_migrations = list(version_migrations)
            # Skip older, already applied pragma versions
            if version <= current_version:
                continue
            # Stop, not doing an incremental migration
            if version != current_version + 1:
                raise RuntimeError(
                    f"Missing migration {current_version + 1} before "
                    f"{version_migrations[0].name}"
                )
            # Stop, wrong migration file numbering
            if len(version_migrations) > 1:
                names = ", ".join(migration.name for migration in version_migrations)
                raise RuntimeError(
                    f"Multiple migration scripts use version {version}: {names}"
                )
            if self._connection.in_transaction:
                raise RuntimeError(
                    "Active transaction ongoing, cannot apply database migration"
                )

            migration = version_migrations[0]
            migration_script = migration.read_text(encoding="utf-8")
            try:
                self._connection.executescript(f"BEGIN IMMEDIATE;\n{migration_script}")
                migrated_version = self._connection.execute(
                    "PRAGMA user_version"
                ).fetchone()[0]
                if migrated_version != version:
                    raise RuntimeError(
                        f"Migration {migration.name} left database version "
                        f"at {migrated_version}; expected {version}"
                    )
                self._connection.commit()
            except sqlite3.Error, RuntimeError:
                if self._connection.in_transaction:
                    self._connection.rollback()
                raise
            # succesful migration
            current_version = version

    @staticmethod
    def _migration_version(migration: Traversable) -> int:
        match = re.match(r"^(\d+)_.*\.sql$", migration.name)
        if match is None:
            raise ValueError(
                f"Migration filename must use the '<version>_<name>.sql' format: "
                f"{migration.name}"
            )
        return int(match.group(1))
