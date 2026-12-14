import argparse
import os
import sqlite3
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.metadata import version
from io import StringIO
from unittest.mock import MagicMock, Mock, patch

from refmanager import index
from refmanager.config import DEFAULT_EXPORT_FILE
from refmanager.exceptions import UserQuitException


class TestIndex(unittest.TestCase):
    def _run_main_with_args(self, *cli_args):
        """Run index.main() with the given command line arguments."""
        repository = MagicMock()
        repository.__enter__.return_value = repository
        app = Mock()
        with (
            patch.object(sys, "argv", ["refmanager", *cli_args]),
            patch("refmanager.index.ConsoleIO", return_value=Mock()),
            patch(
                "refmanager.index.SqliteReferenceRepository",
                return_value=repository,
            ),
            patch("refmanager.index.App", return_value=app),
        ):
            index.main()
        return app

    def test_main_initializes_services_and_runs_selected_command(self):
        for command in ("new", "list", "tags", "export"):
            console_io = Mock()
            repository = MagicMock()
            repository.__enter__.return_value = repository
            app = Mock()

            with (
                patch.object(sys, "argv", ["refmanager", command]),
                patch("refmanager.index.ConsoleIO", return_value=console_io),
                patch(
                    "refmanager.index.SqliteReferenceRepository",
                    return_value=repository,
                ) as repository_class,
                patch("refmanager.index.App", return_value=app) as app_class,
            ):
                index.main()

            repository_class.assert_called_once_with(db_file=index.DATABASE_FILE)
            app_class.assert_called_once_with(
                ref_repository=repository,
                io=console_io,
            )
            app.run.assert_called_once_with(
                command=command,
                export_path=DEFAULT_EXPORT_FILE,
                filters={
                    "author": None,
                    "year": None,
                    "title": None,
                    "publication": None,
                },
                tags=None,
            )

    def test_tags_argument_is_a_list(self):
        command = "new"
        tags = ("tag.1", "tag.2", "tag.3", "many-tags")
        expected = argparse.Namespace(command=command, tag=list(tags))
        parsed_args = []
        original_parse_args = argparse.ArgumentParser.parse_args

        def capture_parse_args(parser, args=None, namespace=None):
            result = original_parse_args(parser, args, namespace)
            parsed_args.append(result)
            return result

        console_io = Mock()
        repository = MagicMock()
        repository.__enter__.return_value = repository
        app = Mock()

        with (
            patch.object(sys, "argv", ["refmanager", command, "--tag", *tags]),
            patch.object(argparse.ArgumentParser, "parse_args", capture_parse_args),
            patch("refmanager.index.ConsoleIO", return_value=console_io),
            patch(
                "refmanager.index.SqliteReferenceRepository",
                return_value=repository,
            ),
            patch("refmanager.index.App", return_value=app),
        ):
            index.main()

        self.assertEqual(parsed_args[0], expected)
        self.assertIsInstance(parsed_args[0].tag, list)

    def test_main_displays_available_commands_when_no_command_is_passed(self):
        help_usage_positional_args = (
            "positional arguments:",
            "COMMAND",
            "new          Create a new reference",
            "list         List all references",
            "export       Export references to BibTex format",
            "quit         Quit the program",
        )
        output = StringIO()
        with patch.object(sys, "argv", ["refmanager"]), redirect_stdout(output):
            index.main()

        for line in help_usage_positional_args:
            self.assertIn(line, output.getvalue())

    def test_main_displays_version_and_exits(self):
        output = StringIO()
        with (
            patch.object(sys, "argv", ["refmanager", "--version"]),
            redirect_stdout(output),
            self.assertRaises(SystemExit) as context,
        ):
            index.main()

        self.assertEqual(context.exception.code, 0)
        self.assertEqual(output.getvalue(), f"refmanager v{version('refmanager')}\n")

    def test_main_rejects_unknown_command(self):
        with (
            patch.object(sys, "argv", ["refmanager", "unknown"]),
            self.assertRaises(SystemExit) as context,
        ):
            index.main()

        self.assertEqual(context.exception.code, 2)  # exit status 2

    def test_main_closes_database_and_exits_on_keyboard_interrupt(self):
        console_io = Mock()
        repository = MagicMock()
        repository.__enter__.return_value = repository
        app = Mock()
        app.run.side_effect = KeyboardInterrupt

        with (
            patch.object(sys, "argv", ["refmanager", "list"]),
            patch("refmanager.index.ConsoleIO", return_value=console_io),
            patch(
                "refmanager.index.SqliteReferenceRepository",
                return_value=repository,
            ),
            patch("refmanager.index.App", return_value=app),
            patch("refmanager.index.sys.exit") as exit_mock,
        ):
            index.main()

        console_io.write.assert_called_once_with(
            f"{os.linesep}User interrupt captured."
        )
        repository.__exit__.assert_called_once()
        exit_mock.assert_called_once_with(130)

    def test_main_closes_database_and_exits_on_user_quit(self):
        console_io = Mock()
        repository = MagicMock()
        repository.__enter__.return_value = repository
        app = Mock()
        app.run.side_effect = UserQuitException("Quitting the program.")

        with (
            patch.object(sys, "argv", ["refmanager", "quit"]),
            patch("refmanager.index.ConsoleIO", return_value=console_io),
            patch(
                "refmanager.index.SqliteReferenceRepository",
                return_value=repository,
            ),
            patch("refmanager.index.App", return_value=app),
            patch("refmanager.index.sys.exit") as exit_mock,
        ):
            index.main()
        console_io.write.assert_called_once_with("Quitting the program.")
        repository.__exit__.assert_called_once()
        exit_mock.assert_called_once_with(0)

    def test_main_runtime_error(self):
        console_io = Mock()
        repository = MagicMock()
        repository.__enter__.return_value = repository
        app = Mock()
        app.run.side_effect = RuntimeError("test RuntimeError")

        with (
            patch.object(sys, "argv", ["refmanager", "list"]),
            patch("refmanager.index.ConsoleIO", return_value=console_io),
            patch(
                "refmanager.index.SqliteReferenceRepository",
                return_value=repository,
            ),
            patch("refmanager.index.App", return_value=app),
            patch("refmanager.index.sys.exit") as exit_mock,
        ):
            index.main()

        console_io.write.assert_called_once_with("ERROR: test RuntimeError")
        exit_mock.assert_called_once_with(1)

    def test_main_sqlite_error(self):
        console_io = Mock()
        repository = MagicMock()
        repository.__enter__.return_value = repository
        app = Mock()
        app.run.side_effect = sqlite3.IntegrityError("test IntegrityError")

        with (
            patch.object(sys, "argv", ["refmanager", "list"]),
            patch("refmanager.index.ConsoleIO", return_value=console_io),
            patch(
                "refmanager.index.SqliteReferenceRepository",
                return_value=repository,
            ),
            patch("refmanager.index.App", return_value=app),
            patch("refmanager.index.sys.exit") as exit_mock,
        ):
            index.main()

        console_io.write.assert_called_once_with("ERROR: test IntegrityError")
        exit_mock.assert_called_once_with(1)

    def test_list_passes_all_filters_to_app(self):
        app = self._run_main_with_args(
            "list",
            "--author",
            "martin",
            "--year",
            "2008",
            "--title",
            "clean",
            "--publication",
            "prentice",
        )
        app.run.assert_called_once_with(
            command="list",
            export_path=DEFAULT_EXPORT_FILE,
            filters={
                "author": "martin",
                "year": 2008,
                "title": "clean",
                "publication": "prentice",
            },
            tags=None,
        )

    def test_list_accepts_short_options(self):
        app = self._run_main_with_args(
            "list", "-a", "martin", "-y", "2008", "-T", "clean", "-p", "prentice"
        )
        app.run.assert_called_once_with(
            command="list",
            export_path=DEFAULT_EXPORT_FILE,
            filters={
                "author": "martin",
                "year": 2008,
                "title": "clean",
                "publication": "prentice",
            },
            tags=None,
        )

    def test_list_passes_only_given_filter_values(self):
        app = self._run_main_with_args("list", "-a", "beck")
        app.run.assert_called_once_with(
            command="list",
            export_path=DEFAULT_EXPORT_FILE,
            filters={
                "author": "beck",
                "year": None,
                "title": None,
                "publication": None,
            },
            tags=None,
        )

    def test_list_rejects_non_integer_year(self):
        error_output = StringIO()
        with (
            redirect_stderr(error_output),
            self.assertRaises(SystemExit) as context,
        ):
            self._run_main_with_args("list", "--year", "abc")

        self.assertEqual(context.exception.code, 2)
        self.assertIn("invalid int value", error_output.getvalue())

    def test_list_passes_tags_to_app(self):
        app = self._run_main_with_args("list", "--tag", "ketterä", "scrum")
        self.assertEqual(app.run.call_args.kwargs["tags"], ["ketterä", "scrum"])

    def test_export_passes_tags_to_app(self):
        app = self._run_main_with_args("export", "--tag", "python", "export")
        self.assertEqual(app.run.call_args.kwargs["tags"], ["python", "export"])
        app.run.assert_called_once_with(
            command="export",
            export_path=DEFAULT_EXPORT_FILE,
            filters={
                "author": None,
                "year": None,
                "title": None,
                "publication": None,
            },
            tags=["python", "export"],
        )
