from datetime import datetime

import uuid_utils
from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Table, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, BaseModelMixin

blog_post_category_map = Table(
    "blog_post_category_map",
    Base.metadata,
    Column("post_id", Integer, ForeignKey("blog_posts.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", Integer, ForeignKey("blog_categories.id", ondelete="CASCADE"), primary_key=True),
)


class BlogCategoryModel(BaseModelMixin, Base):
    __tablename__ = "blog_categories"
    __table_args__ = (Index("ix_blog_categories_slug", "slug"), Index("ix_blog_categories_parent_id", "parent_id"))

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("blog_categories.id", ondelete="SET NULL"), nullable=True)


class BlogPostModel(BaseModelMixin, Base):
    __tablename__ = "blog_posts"
    __table_args__ = (
        Index("ix_blog_posts_slug", "slug"),
        Index("ix_blog_posts_author_id", "author_id"),
        Index("ix_blog_posts_status", "status"),
        # The public feed's exact query: published, undeleted, newest first.
        # Partial, so drafts do not inflate the index the public site depends on.
        Index("ix_blog_posts_published_feed", "published_at", postgresql_where=Column("status") == "published"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str] = mapped_column(String(300), unique=True, nullable=False)
    excerpt: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    cover_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # SET NULL, not CASCADE: removing a staff account must not delete the posts
    # they wrote.
    author_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)
    meta_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    meta_description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    categories: Mapped[list[BlogCategoryModel]] = relationship(
        "BlogCategoryModel", secondary=blog_post_category_map, lazy="joined"
    )
