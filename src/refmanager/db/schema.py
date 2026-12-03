# List of columns the SQL statements use below.
_REFERENCE_COLUMNS = (
    "reference_id",
    "type",
    "title",
    "author",
    "author_type",
    "year",
    "publisher",
    "journal",
    "volume",
    "issue",
    "pages",
    "url",
    "accessed_on",
    "proceedings",
    "institution",
    "thesis_type",
    "tags",
    "doi",
)
_REFERENCE_COLUMN_LIST = ", ".join(_REFERENCE_COLUMNS)


# The "excluded." prefix causes the "column" to refer to the value for column that
# would have been inserted had there been no conflict.
# See: https://www.sqlite.org/lang_upsert.html
_REFERENCE_UPDATE_LIST = ", ".join(
    f"{column} = excluded.{column}"
    for column in _REFERENCE_COLUMNS
    if column != "reference_id"
)


# Create references table to the database
CREATE_REFERENCES_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS "references" (
    reference_id TEXT NOT NULL PRIMARY KEY,
    type TEXT NOT NULL,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER NOT NULL,
    publisher TEXT,
    journal TEXT,
    volume TEXT,
    issue TEXT,
    pages TEXT,
    url TEXT,
    accessed_on TEXT,
    proceedings TEXT,
    institution TEXT,
    thesis_type TEXT
);
"""

# Get all references from the database
FIND_ALL_REFERENCES_SQL = f"""
SELECT {_REFERENCE_COLUMN_LIST} FROM "references" ORDER BY author, year;
"""

# Find by ID
FIND_REFERENCES_BY_ID_SQL = f"""
SELECT {_REFERENCE_COLUMN_LIST} FROM "references" WHERE reference_id = ?;
"""

# Delete by ID
DELETE_REFERENCE_SQL = """
DELETE FROM "references" WHERE reference_id = ?;
"""

# Save new a reference to the database or update existing (UPSERT).
# Using named style instead of qmark style.
# See: https://docs.python.org/3/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries # pylint: disable=line-too-long
UPSERT_REFERENCE_SQL = f"""
INSERT INTO "references" ( {_REFERENCE_COLUMN_LIST} )
VALUES (
    :reference_id,
    :type,
    :title,
    :author,
    :author_type,
    :year,
    :publisher,
    :journal,
    :volume,
    :issue,
    :pages,
    :url,
    :accessed_on,
    :proceedings,
    :institution,
    :thesis_type,
    :tags,
    :doi
)
ON CONFLICT(reference_id) DO UPDATE SET {_REFERENCE_UPDATE_LIST};
"""
