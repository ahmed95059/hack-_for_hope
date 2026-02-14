from sqlalchemy import text

from app.db.session import engine


PATCHES = [
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS is_anonymous BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS program_name VARCHAR(128) NOT NULL DEFAULT 'Non specifie'",
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS abuser_first_name_encrypted TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS abuser_last_name_encrypted TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS child_first_name_encrypted TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS child_last_name_encrypted TEXT NOT NULL DEFAULT ''",
]


def apply_schema_patches() -> None:
    with engine.begin() as connection:
        for statement in PATCHES:
            connection.execute(text(statement))
