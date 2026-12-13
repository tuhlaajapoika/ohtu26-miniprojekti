from dataclasses import asdict
from sqlite3 import Connection
from uuid import uuid7

from refmanager.db.schema import CREATE_REFERENCES_TABLE_SQL
from refmanager.models.reference import (
    AUTHOR_TYPE_ORGANIZATION,
    Article,
    Book,
    Conference,
    Reference,
    Thesis,
    Website,
)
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
    connection.execute("PRAGMA user_version = 0")
    create_tables(connection)


@staticmethod
def warm_up_database(connection: Connection) -> int:
    """Insert sample references if the database currently contains none.

    Returns the number of inserted examples, or zero when references already exist.
    """
    examples = (
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            title="Cognitive apprenticeship: making thinking visible",
            author="Allan Collins and John Seely Brown and Ann Holum",
            year=1991,
            journal="American Educator",
            volume="6",
            issue="1",
            pages="38-46",
            tags="example,sample",
        ),
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            title="Computing Machinery and Intelligence",
            author="Alan M. Turing",
            year=1950,
            doi="10.1093/mind/LIX.236.433",
            journal="Mind",
            tags="example,sample",
        ),
        # From the BibTex docs, sample includes month and doi.
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Article.ref_type_label,
            title="The UNIX Time-Sharing System",
            author="Dennis M. Ritchie and Ken Thompson",
            year=1974,
            journal="Communications of the ACM",
            volume="17",
            issue="7",
            pages="365-375",
            # month = "jul",
            doi="10.1145/361011.361061",
            tags="example,sample",
        ),
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Book.ref_type_label,
            title="The {\\TeX}book",
            author="Donald E. Knuth",
            year=1984,
            publisher="Addison-Wesley",
            tags="example,introduction",
        ),
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Website.ref_type_label,
            title="Reference Manager Project",
            author="Projects Development Ltd",
            author_type=AUTHOR_TYPE_ORGANIZATION,
            year=2025,
            url="https://example.com/",
            accessed_on="2026-12-01",
            tags="example,online",
        ),
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Conference.ref_type_label,
            title="Extreme Apprenticeship Method in Teaching Programming for Beginners",
            author="Arto Vihavainen and Matti Paksula and Matti Luukkainen",
            year=2011,
            proceedings="SIGCSE '11: Proceedings of the 42nd SIGCSE technical symposium "
            + "on Computer science education",
            doi="https://doi.org/10.1145/1953163.1953196",
            tags="example,sample",
        ),
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Website.ref_type_label,
            title="OCI Image Format Specification",
            author="Open Container Initiative",
            author_type=AUTHOR_TYPE_ORGANIZATION,
            year=2025,
            url="https://specs.opencontainers.org/image-spec/?v=v1.1.1",
            accessed_on="2026-05-31",
            tags="example,sample,container",
        ),
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Book.ref_type_label,
            title="Clean Code: A Handbook of Agile Software Craftsmanship",
            author="Robert Martin",
            year=2008,
            publisher="Prentice Hall",
            tags="example,sample",
        ),
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Thesis.ref_type_label,
            title="My Bachelor's Thesis",
            author="Maija Meikäläinen",
            year=2000,
            institution="University of Jyväskylä",
            thesis_type="Kandidaatin tutkielma",
            tags="example,sample",
        ),
        ReferenceDTO(
            ref_id=uuid7(),
            ref_type=Reference.ref_type_label,
            title="Mastering General References",
            author="Matti Meikäläinen",
            year=2000,
            tags="example,sample",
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
                institution, thesis_type, tags, doi, author_type
            ) VALUES (
                :reference_id, :type, :title, :author, :year, :publisher,
                :journal, :volume, :issue, :pages, :url, :accessed_on,
                :proceedings, :institution, :thesis_type, :tags, :doi,
                :author_type
            );
            """,
            records,
        )
    return len(records)
