"""Create protected course video asset metadata."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "a91c7e5d2b40"
down_revision = "f7b2c9d4a681"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "course_video_assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "uuid",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("uuid_generate_v7()"),
            nullable=False,
        ),
        sa.Column(
            "course_id",
            sa.Integer(),
            sa.ForeignKey("courses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("lesson_key", sa.String(length=160), nullable=False),
        sa.Column("original_filename", sa.String(length=500), nullable=False),
        sa.Column("source_key", sa.String(length=1000), nullable=False),
        sa.Column("hls_key", sa.String(length=1000), nullable=True),
        sa.Column("content_type", sa.String(length=150), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("duration_seconds", sa.Numeric(10, 2), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default="uploaded",
            nullable=False,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "uploaded_by_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
    )

    op.create_index(
        "ix_course_video_assets_course_lesson",
        "course_video_assets",
        ["course_id", "lesson_key"],
    )
    op.create_index(
        "ix_course_video_assets_status",
        "course_video_assets",
        ["status"],
    )
    op.create_index(
        "uq_course_video_assets_active_lesson",
        "course_video_assets",
        ["course_id", "lesson_key"],
        unique=True,
        postgresql_where=sa.text("is_active AND deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_course_video_assets_active_lesson",
        table_name="course_video_assets",
    )
    op.drop_index(
        "ix_course_video_assets_status",
        table_name="course_video_assets",
    )
    op.drop_index(
        "ix_course_video_assets_course_lesson",
        table_name="course_video_assets",
    )
    op.drop_table("course_video_assets")