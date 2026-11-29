import uuid
from dataclasses import asdict
from sqlite3 import Connection

from refmanager.db.schema import CREATE_REFERENCES_TABLE_SQL
from refmanager.models.reference import Article, Book, Website
from refmanager.models.reference_dto import ReferenceDTO


@staticmethod
def drop_tables(connection: Connection):
    """Drop the "references" table from the database if it exists."""
    cursor = connection.cursor()
    try:
        cursor.execute("""DROP TABLE IF EXISTS "references";""")
    finally:
        cursor.close()
        connection.commit()


@staticmethod
def create_tables(connection: Connection):
    """Create the "references" table in the database if it does not exist."""
    cursor = connection.cursor()
    try:
        cursor.execute(CREATE_REFERENCES_TABLE_SQL)
    finally:
        cursor.close()
        connection.commit()


@staticmethod
def table_exists(connection: Connection) -> bool:
    """Check if the "references" table exists in the database."""
    cursor = connection.cursor()
    try:
        row = cursor.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='references';
            """
        ).fetchone()
        return row is not None
    finally:
        cursor.close()


@staticmethod
def initialize_database(connection: Connection):
    """Initialize the database with drop and create tables."""
    drop_tables(connection)
    create_tables(connection)


@staticmethod
def warm_up_database(connection: Connection) -> int:
    """Insert sample references if the database currently contains none.

    Returns the number of inserted examples, or zero when references already exist.
    """
    examples = (
        ReferenceDTO(
            ref_id=uuid.uuid7(),
            ref_type=Article.reference_type,
            title="A Sample Article for BibTeX Export",
            author="Alex Example",
            year=2025,
            journal="Journal of Example Studies",
            volume="1",
            issue="1",
            pages="1-10",
            tags="example,sample",
        ),
        ReferenceDTO(
            ref_id=uuid.uuid7(),
            ref_type=Book.reference_type,
            title="An Introduction to Reference Management",
            author="Jamie Example",
            year=2023,
            publisher="Example Press",
            tags="example,introduction",
        ),
        ReferenceDTO(
            ref_id=uuid.uuid7(),
            ref_type=Website.reference_type,
            title="Reference Manager Project",
            author="Project Team",
            year=2025,
            url="https://example.com/",
            accessed_on="1970-01-01",
            tags="example,online",
        ),
    )
    records = []
    for example in examples:
        record = asdict(example)
        record["reference_id"] = str(record.pop("ref_id"))
        record["type"] = record.pop("ref_type")
        records.append(record)

    with connection:
        connection.execute("BEGIN IMMEDIATE")
        existing_reference = connection.execute(
            'SELECT 1 FROM "references" LIMIT 1'
        ).fetchone()
        if existing_reference is not None:
            return 0
        connection.executemany(
            """
            INSERT INTO "references" (
                reference_id, type, title, author, year, publisher, journal,
                volume, issue, pages, url, accessed_on, proceedings,
                institution, thesis_type, tags
            ) VALUES (
                :reference_id, :type, :title, :author, :year, :publisher,
                :journal, :volume, :issue, :pages, :url, :accessed_on,
                :proceedings, :institution, :thesis_type, :tags
            );
            """,
            records,
        )
    return len(records)
