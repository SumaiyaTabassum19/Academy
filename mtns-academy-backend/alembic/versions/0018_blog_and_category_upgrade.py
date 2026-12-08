"""Add blog tables; give course_categories a slug, a parent, and a type

Revision ID: 0018
Revises: 0017
Create Date: 2026-08-26

The slug backfill is the interesting part. `slugify` is lossy — "C++ Basics" and
"C Basics" both reduce to "c-basics" — while `slug` is UNIQUE. So the column is
added nullable, filled with a deterministic suffix for every duplicate, and only
then made NOT NULL. Doing it in one step would fail on any real dataset with
near-duplicate category names.

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0018"
down_revision: str | Sequence[str] | None = "0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ---------------------------------------------------------- categories
    op.add_column("course_categories", sa.Column("slug", sa.String(length=200), nullable=True))
    op.add_column(
        "course_categories", sa.Column("type", sa.String(length=20), server_default="academic", nullable=False)
    )
    op.add_column("course_categories", sa.Column("parent_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_course_categories_parent_id",
        "course_categories",
        "course_categories",
        ["parent_id"],
        ["id"],
        ondelete="SET NULL",
    )

    _backfill_slugs("course_categories")

    op.alter_column("course_categories", "slug", nullable=False)
    op.create_unique_constraint("uq_course_categories_slug", "course_categories", ["slug"])
    op.create_index("ix_course_categories_slug", "course_categories", ["slug"])
    op.create_index("ix_course_categories_parent_id", "course_categories", ["parent_id"])
    op.create_index("ix_course_categories_type", "course_categories", ["type"])

    # --------------------------------------------------------------- blog
    op.create_table(
        "blog_categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("uuid", sa.UUID(), server_default=sa.text("uuid_generate_v7()"), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("slug"),
        sa.ForeignKeyConstraint(["parent_id"], ["blog_categories.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_blog_categories_slug", "blog_categories", ["slug"])
    op.create_index("ix_blog_categories_parent_id", "blog_categories", ["parent_id"])

    op.create_table(
        "blog_posts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("uuid", sa.UUID(), server_default=sa.text("uuid_generate_v7()"), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("slug", sa.String(length=300), nullable=False),
        sa.Column("excerpt", sa.String(length=500), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("cover_image_url", sa.String(length=500), nullable=True),
        sa.Column("author_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("view_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("meta_title", sa.String(length=200), nullable=True),
        sa.Column("meta_description", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("slug"),
        # SET NULL: removing a staff account must not delete their posts.
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_blog_posts_slug", "blog_posts", ["slug"])
    op.create_index("ix_blog_posts_author_id", "blog_posts", ["author_id"])
    op.create_index("ix_blog_posts_status", "blog_posts", ["status"])
    # Partial: the public feed's exact predicate, so drafts do not inflate it.
    op.create_index(
        "ix_blog_posts_published_feed", "blog_posts", ["published_at"], postgresql_where=sa.text("status = 'published'")
    )

    op.create_table(
        "blog_post_category_map",
        sa.Column("post_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        # Composite PK, so the same category cannot be attached twice.
        sa.PrimaryKeyConstraint("post_id", "category_id"),
        sa.ForeignKeyConstraint(["post_id"], ["blog_posts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["category_id"], ["blog_categories.id"], ondelete="CASCADE"),
    )


def _backfill_slugs(table: str) -> None:
    """Fill `slug` from `name`, suffixing every collision.

    Done in SQL rather than by loading rows into Python: the same statement then
    runs identically against a developer database and a production one, and
    nothing depends on the migration process's Python environment.

    `regexp_replace` mirrors `app.core.slugify.slugify`: lowercase, drop
    everything that is not a word character/space/hyphen, collapse runs of
    whitespace and underscores to a single hyphen, then trim hyphens.
    """
    op.execute(
        sa.text(f"""
        WITH slugged AS (
            SELECT
                id,
                NULLIF(
                    regexp_replace(
                        regexp_replace(
                            regexp_replace(lower(btrim(name)), '[^\\w\\s-]', '', 'g'),
                            '[\\s_-]+', '-', 'g'
                        ),
                        '^-+|-+$', '', 'g'
                    ),
                    ''
                ) AS base
            FROM {table}
        ), numbered AS (
            SELECT
                id,
                COALESCE(base, 'untitled') AS base,
                ROW_NUMBER() OVER (PARTITION BY COALESCE(base, 'untitled') ORDER BY id) AS n
            FROM slugged
        )
        UPDATE {table} AS t
        SET slug = CASE WHEN numbered.n = 1
                        THEN left(numbered.base, 200)
                        ELSE left(numbered.base, 200 - length('-' || numbered.n)) || '-' || numbered.n
                   END
        FROM numbered
        WHERE t.id = numbered.id
        """)
    )


def downgrade() -> None:
    op.drop_table("blog_post_category_map")
    op.drop_index("ix_blog_posts_published_feed", table_name="blog_posts")
    op.drop_index("ix_blog_posts_status", table_name="blog_posts")
    op.drop_index("ix_blog_posts_author_id", table_name="blog_posts")
    op.drop_index("ix_blog_posts_slug", table_name="blog_posts")
    op.drop_table("blog_posts")
    op.drop_index("ix_blog_categories_parent_id", table_name="blog_categories")
    op.drop_index("ix_blog_categories_slug", table_name="blog_categories")
    op.drop_table("blog_categories")

    op.drop_index("ix_course_categories_type", table_name="course_categories")
    op.drop_index("ix_course_categories_parent_id", table_name="course_categories")
    op.drop_index("ix_course_categories_slug", table_name="course_categories")
    op.drop_constraint("uq_course_categories_slug", "course_categories", type_="unique")
    op.drop_constraint("fk_course_categories_parent_id", "course_categories", type_="foreignkey")
    op.drop_column("course_categories", "parent_id")
    op.drop_column("course_categories", "type")
    op.drop_column("course_categories", "slug")
