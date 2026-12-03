ALTER TABLE "references"
ADD COLUMN author_type TEXT NOT NULL DEFAULT 'person';
PRAGMA user_version=4;
