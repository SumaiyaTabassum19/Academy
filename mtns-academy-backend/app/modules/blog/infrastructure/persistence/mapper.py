from app.modules.blog.domain.entities import BlogCategory, BlogPost, BlogPostStatus
from app.modules.blog.infrastructure.persistence.models import BlogCategoryModel, BlogPostModel


def map_category_to_domain(orm: BlogCategoryModel) -> BlogCategory:
    return BlogCategory(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        name=orm.name,
        slug=orm.slug,
        description=orm.description,
        parent_id=orm.parent_id,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def map_category_to_persistence(entity: BlogCategory) -> BlogCategoryModel:
    return BlogCategoryModel(
        id=entity.id,
        uuid=entity.uuid,
        name=entity.name,
        slug=entity.slug,
        description=entity.description,
        parent_id=entity.parent_id,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


def map_post_to_domain(orm: BlogPostModel) -> BlogPost:
    return BlogPost(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        title=orm.title,
        slug=orm.slug,
        excerpt=orm.excerpt,
        content=orm.content,
        cover_image_url=orm.cover_image_url,
        author_id=orm.author_id,
        status=BlogPostStatus(orm.status),
        published_at=orm.published_at,
        view_count=orm.view_count,
        category_ids=[c.id for c in orm.categories],
        category_names=[c.name for c in orm.categories],
        meta_title=orm.meta_title,
        meta_description=orm.meta_description,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_post_to_persistence(entity: BlogPost) -> BlogPostModel:
    return BlogPostModel(
        id=entity.id,
        uuid=entity.uuid,
        title=entity.title,
        slug=entity.slug,
        excerpt=entity.excerpt,
        content=entity.content,
        cover_image_url=entity.cover_image_url,
        author_id=entity.author_id,
        status=entity.status.value,
        published_at=entity.published_at,
        view_count=entity.view_count,
        meta_title=entity.meta_title,
        meta_description=entity.meta_description,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        deleted_at=entity.deleted_at,
    )
