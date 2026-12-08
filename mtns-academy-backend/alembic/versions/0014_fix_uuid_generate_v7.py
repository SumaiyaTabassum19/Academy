"""Repair uuid_generate_v7(), which has never produced a valid UUID

Revision ID: 0014
Revises: 0013
Create Date: 2026-08-26

Two independent defects in the definition from migration 0002:

1. ``int8send()`` returns 8 bytes, but ``overlay(... PLACING int8send(ts) FROM 1
   FOR 6)`` replaces only 6 of them. The result grew to 18 bytes, so the cast to
   ``uuid`` failed on a 36-character hex string.
2. ``gen_random_bytes()`` lives in the pgcrypto extension, which no migration
   ever created.

Nothing broke visibly because every model also carries a Python-side
``default=uuid_utils.uuid7``, so the ORM never exercised the server default.
Anything inserting outside the ORM — a data migration, a manual fix, a raw-SQL
seed — would have failed.

PostgreSQL 18 ships a native ``uuidv7()``; this delegates to it when present and
otherwise uses a corrected plpgsql implementation that needs no extension.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0014"
down_revision: str | Sequence[str] | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


FIXED = """
CREATE OR REPLACE FUNCTION uuid_generate_v7() RETURNS uuid
LANGUAGE plpgsql
AS $$
DECLARE
    unix_ts_ms bigint;
    uuid_bytes bytea;
BEGIN
    -- PostgreSQL 18+ implements this natively; prefer it when available.
    BEGIN
        RETURN uuidv7();
    EXCEPTION WHEN undefined_function THEN
        NULL;
    END;

    unix_ts_ms := (extract(epoch FROM clock_timestamp()) * 1000)::bigint;

    -- Start from 16 random bytes, then overwrite the first 6 with the
    -- timestamp. int8send() gives 8 bytes big-endian, so take its low 6.
    uuid_bytes := decode(replace(gen_random_uuid()::text, '-', ''), 'hex');
    uuid_bytes := overlay(
        uuid_bytes PLACING substring(int8send(unix_ts_ms) FROM 3 FOR 6) FROM 1 FOR 6
    );

    -- Version 7 in the high nibble of byte 6; RFC 4122 variant in byte 8.
    uuid_bytes := set_byte(uuid_bytes, 6, (get_byte(uuid_bytes, 6) & 15) | 112);
    uuid_bytes := set_byte(uuid_bytes, 8, (get_byte(uuid_bytes, 8) & 63) | 128);

    RETURN encode(uuid_bytes, 'hex')::uuid;
END;
$$;
"""

ORIGINAL = """
CREATE OR REPLACE FUNCTION uuid_generate_v7() RETURNS uuid
LANGUAGE plpgsql
AS $$
DECLARE
    unix_ts_ms bigint;
    rand_bytes bytea;
    uuid_bytes bytea;
BEGIN
    unix_ts_ms := (extract(epoch FROM clock_timestamp()) * 1000)::bigint;
    rand_bytes := gen_random_bytes(10);
    uuid_bytes := overlay(
        overlay(
            '\\x00000000000000000000000000000000'::bytea
            PLACING int8send(unix_ts_ms) FROM 1 FOR 6
        )
        PLACING rand_bytes FROM 7 FOR 10
    );
    uuid_bytes := set_byte(uuid_bytes, 6, (get_byte(uuid_bytes, 6) & 15) | 112);
    uuid_bytes := set_byte(uuid_bytes, 8, (get_byte(uuid_bytes, 8) & 63) | 128);
    RETURN encode(uuid_bytes, 'hex')::uuid;
END;
$$;
"""


def upgrade() -> None:
    op.execute(FIXED)


def downgrade() -> None:
    op.execute(ORIGINAL)
