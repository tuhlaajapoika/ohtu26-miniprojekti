import argparse
import os
import sqlite3
import sys

from refmanager.app import App
from refmanager.config import DATABASE_FILE, DEFAULT_EXPORT_FILE
from refmanager.db.sqlite_reference_repository import SqliteReferenceRepository
from refmanager.exceptions import UserQuitException
from refmanager.io.console_io import ConsoleIO


def main() -> None: # pylint: disable=too-many-statements
    """Function that prepares args, services and starts the main program."""
    parser = argparse.ArgumentParser(
        prog="refmanager",
        description="Manage academic references with ease",
        formatter_class=lambda prog: argparse.HelpFormatter(prog, width=80),
    )

    cmdparser = parser.add_subparsers(
        prog="refmanager", dest="command", metavar="COMMAND"
    )

    # Tag ----------------------------------------------------------------------
    tag_parser = argparse.ArgumentParser(add_help=False)
    tag_parser.add_argument(
        "-t",
        "--tag",
        nargs="+",
        help="Specify one or more tags",
    )

    # New ----------------------------------------------------------------------
    cmdparser.add_parser(
        "new",
        help="Create a new reference",
        description=(
            "Create new references interactively by filling required and optional fields"
        ),
        parents=[tag_parser],
        formatter_class=lambda prog: argparse.HelpFormatter(prog, width=80),
    )

    # DOI ----------------------------------------------------------------------
    cmdparser.add_parser(
        "doi",
        help="Create a reference using a DOI",
        description="Fetch reference metadata from Crossref using a DOI",
        formatter_class=lambda prog: argparse.HelpFormatter(prog, width=80),
    )

    # Delete -------------------------------------------------------------------
    cmdparser.add_parser(
        "delete",
        help="Delete an existing reference",
        description=("Select and delete one or more references"),
        parents=[tag_parser],
        formatter_class=lambda prog: argparse.HelpFormatter(prog, width=80),
    )

    # Edit -------------------------------------------------------------------
    edit_parser = cmdparser.add_parser(
        "edit",
        help="Edit a reference",
        description="Edit a selected reference or tag",
        formatter_class=lambda prog: argparse.HelpFormatter(prog, width=80),
    )
    edit_parser.add_argument(
        "-t",
        "--tag",
        nargs="+",
        help="Specify a tag to be updated",
    )
    edit_parser.add_argument(
        "-d",
        "--doi",
        nargs="?",
        const="",
        default=None,
        help="Edit DOI of a reference (give DOI after the flag)",
    )

    # List ---------------------------------------------------------------------
    list_parser = cmdparser.add_parser(
        "list",
        help="List all references",
        description="List all saved references in human readable format",
        parents=[tag_parser],
        formatter_class=lambda prog: argparse.HelpFormatter(prog, width=80),
    )
    list_parser.add_argument(
        "-a",
        "--author",
        help="Show only references whose author contains this text",
    )
    list_parser.add_argument(
        "-y",
        "--year",
        type=int,
        help="Show only references from this year",
    )
    list_parser.add_argument(
        "-T",
        "--title",
        help="Show only references whose title contains this text",
    )
    list_parser.add_argument(
        "-p",
        "--publication",
        help="Show only references whose journal, publisher, proceedings "
        "or institution contains this text",
    )

    # Tags ---------------------------------------------------------------------
    cmdparser.add_parser(
        "tags",
        help="List all saved tags",
        description="List all tags in use and how many references use each",
        formatter_class=lambda prog: argparse.HelpFormatter(prog, width=80),
    )

    # Export -------------------------------------------------------------------
    export_parser = cmdparser.add_parser(
        "export",
        help="Export references to BibTex format",
        description="Export references to a .bib file in BibTex format",
        parents=[tag_parser],
        formatter_class=lambda prog: argparse.HelpFormatter(prog, width=80),
    )
    export_parser.add_argument(
        "-o",
        "--output",
        default=DEFAULT_EXPORT_FILE,
        help=f"Output file path (default: {DEFAULT_EXPORT_FILE})",
    )

    # Quit ---------------------------------------------------------------------
    cmdparser.add_parser("quit", help="Quit the program")

    args = parser.parse_args()

    # When user does not give a command, print help
    if args.command is None:
        parser.print_help()
        return

    # Prepare and run
    console_io = ConsoleIO()
    try:
        with SqliteReferenceRepository(db_file=DATABASE_FILE) as repository:
            app = App(ref_repository=repository, io=console_io)
            app.run(
                command=args.command,
                export_path=getattr(args, "output", DEFAULT_EXPORT_FILE),
                filters={
                    "author": getattr(args, "author", None),
                    "year": getattr(args, "year", None),
                    "title": getattr(args, "title", None),
                    "publication": getattr(args, "publication", None),
                },
                tags=getattr(args, "tag", None),
                doi_edit=bool(getattr(args, "doi", None)),
            )

    except KeyboardInterrupt:
        console_io.write(f"{os.linesep}User interrupt captured.")
        sys.exit(130)
    except UserQuitException as message:
        console_io.write(f"{message}")
        sys.exit(0)
    except RuntimeError as e:
        console_io.write(f"ERROR: {e}")
        sys.exit(1)
    except ValueError as e:
        console_io.write(f"ERROR: {e}")
        sys.exit(1)
    except OSError as e:
        console_io.write(f"ERROR: {e}")
        sys.exit(1)
    except sqlite3.IntegrityError as e:
        console_io.write(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
