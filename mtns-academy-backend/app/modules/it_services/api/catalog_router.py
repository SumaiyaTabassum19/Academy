from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_permission
from app.core.database import get_db
from app.core.response import SuccessEnvelope
from app.modules.it_services.infrastructure.persistence.catalog_models import (
    ITServiceCatalogModel,
    RDServiceCatalogModel,
)


UPLOAD_ROOT = Path("/app/uploads")
MAX_IMAGE_SIZE = 5 * 1024 * 1024

IMAGE_SIGNATURES = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/webp": (b"RIFF",),
}

IMAGE_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


class CatalogCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=2, max_length=255)
    short_title: str | None = Field(default=None, max_length=255)
    slug: str = Field(min_length=2, max_length=255)
    category: str = Field(min_length=1, max_length=150)
    summary: str = Field(min_length=1)
    description: str = Field(min_length=1)
    ideal_for: list[str] = Field(default_factory=list)
    deliverables: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    price: Decimal | None = Field(default=None, ge=0)
    image_url: str | None = Field(default=None, max_length=1000)
    is_available: bool = True
    sort_order: int = 0


class CatalogUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=2, max_length=255)
    short_title: str | None = Field(default=None, max_length=255)
    slug: str | None = Field(default=None, min_length=2, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=150)
    summary: str | None = None
    description: str | None = None
    ideal_for: list[str] | None = None
    deliverables: list[str] | None = None
    technologies: list[str] | None = None
    price: Decimal | None = Field(default=None, ge=0)
    image_url: str | None = Field(default=None, max_length=1000)
    is_available: bool | None = None
    sort_order: int | None = None


def serialize_service(item: Any) -> dict[str, Any]:
    return {
        "uuid": str(item.uuid),
        "title": item.title,
        "short_title": item.short_title,
        "slug": item.slug,
        "category": item.category,
        "summary": item.summary,
        "description": item.description,
        "ideal_for": item.ideal_for or [],
        "deliverables": item.deliverables or [],
        "technologies": item.technologies or [],
        "price": str(item.price) if item.price is not None else None,
        "image_url": item.image_url,
        "is_available": item.is_available,
        "sort_order": item.sort_order,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


def build_catalog_router(
    *,
    model: type,
    prefix: str,
    permission_prefix: str,
    upload_folder: str,
    tag: str,
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.get(
        "/public",
        response_model=SuccessEnvelope[dict],
        summary=f"List available {tag}",
    )
    async def public_list(
        db: AsyncSession = Depends(get_db),
    ):
        result = await db.execute(
            select(model)
            .where(model.is_available.is_(True))
            .order_by(model.sort_order.asc(), model.id.asc())
        )
        items = result.scalars().all()
        return SuccessEnvelope(
            statusCode=200,
            data={"items": [serialize_service(item) for item in items]},
        )

    @router.get(
        "/public/{slug}",
        response_model=SuccessEnvelope[dict],
        summary=f"Get an available {tag} item",
    )
    async def public_detail(
        slug: str,
        db: AsyncSession = Depends(get_db),
    ):
        result = await db.execute(
            select(model).where(
                model.slug == slug,
                model.is_available.is_(True),
            )
        )
        item = result.scalar_one_or_none()

        if item is None:
            raise HTTPException(status_code=404, detail="Service not found")

        return SuccessEnvelope(
            statusCode=200,
            data=serialize_service(item),
        )

    @router.get(
        "",
        response_model=SuccessEnvelope[dict],
        dependencies=[Depends(require_permission(f"{permission_prefix}:list"))],
        summary=f"Admin list {tag}",
    )
    async def admin_list(
        db: AsyncSession = Depends(get_db),
    ):
        result = await db.execute(
            select(model).order_by(model.sort_order.asc(), model.id.asc())
        )
        items = result.scalars().all()

        return SuccessEnvelope(
            statusCode=200,
            data={
                "items": [serialize_service(item) for item in items],
                "total": len(items),
            },
        )

    @router.post(
        "",
        status_code=201,
        response_model=SuccessEnvelope[dict],
        dependencies=[Depends(require_permission(f"{permission_prefix}:create"))],
        summary=f"Create {tag}",
    )
    async def create_service(
        payload: CatalogCreateRequest,
        db: AsyncSession = Depends(get_db),
    ):
        existing = await db.execute(
            select(model.id).where(model.slug == payload.slug)
        )
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(status_code=409, detail="Service slug already exists")

        item = model(**payload.model_dump())
        db.add(item)
        await db.flush()
        await db.refresh(item)

        return SuccessEnvelope(
            statusCode=201,
            data=serialize_service(item),
        )

    @router.patch(
        "/{service_uuid}",
        response_model=SuccessEnvelope[dict],
        dependencies=[Depends(require_permission(f"{permission_prefix}:update"))],
        summary=f"Update {tag}",
    )
    async def update_service(
        service_uuid: uuid.UUID,
        payload: CatalogUpdateRequest,
        db: AsyncSession = Depends(get_db),
    ):
        result = await db.execute(
            select(model).where(model.uuid == service_uuid)
        )
        item = result.scalar_one_or_none()

        if item is None:
            raise HTTPException(status_code=404, detail="Service not found")

        changes = payload.model_dump(exclude_unset=True)

        if "slug" in changes and changes["slug"] != item.slug:
            existing = await db.execute(
                select(model.id).where(
                    model.slug == changes["slug"],
                    model.id != item.id,
                )
            )
            if existing.scalar_one_or_none() is not None:
                raise HTTPException(status_code=409, detail="Service slug already exists")

        for key, value in changes.items():
            setattr(item, key, value)

        item.updated_at = datetime.now(UTC)
        await db.flush()
        await db.refresh(item)

        return SuccessEnvelope(
            statusCode=200,
            data=serialize_service(item),
        )

    @router.delete(
        "/{service_uuid}",
        response_model=SuccessEnvelope[dict],
        dependencies=[Depends(require_permission(f"{permission_prefix}:delete"))],
        summary=f"Delete {tag}",
    )
    async def delete_service(
        service_uuid: uuid.UUID,
        db: AsyncSession = Depends(get_db),
    ):
        result = await db.execute(
            select(model).where(model.uuid == service_uuid)
        )
        item = result.scalar_one_or_none()

        if item is None:
            raise HTTPException(status_code=404, detail="Service not found")

        deleted_uuid = str(item.uuid)
        await db.delete(item)
        await db.flush()

        return SuccessEnvelope(
            statusCode=200,
            data={"uuid": deleted_uuid, "deleted": True},
        )

    @router.post(
        "/image",
        response_model=SuccessEnvelope[dict],
        dependencies=[Depends(require_permission(f"{permission_prefix}:update"))],
        summary=f"Upload {tag} image",
    )
    async def upload_image(
        request: Request,
        file: UploadFile = File(...),
    ):
        content_type = (file.content_type or "").lower()
        if content_type not in IMAGE_SIGNATURES:
            raise HTTPException(status_code=415, detail="Only JPG, PNG and WEBP images are allowed")

        content = await file.read(MAX_IMAGE_SIZE + 1)
        if not content or len(content) > MAX_IMAGE_SIZE:
            raise HTTPException(status_code=413, detail="Image must be 5 MB or smaller")

        signatures = IMAGE_SIGNATURES[content_type]
        if not any(content.startswith(signature) for signature in signatures):
            raise HTTPException(status_code=415, detail="Invalid image file")

        if content_type == "image/webp" and content[8:12] != b"WEBP":
            raise HTTPException(status_code=415, detail="Invalid WEBP image")

        destination = UPLOAD_ROOT / upload_folder
        destination.mkdir(parents=True, exist_ok=True)

        filename = f"{uuid.uuid4().hex}{IMAGE_EXTENSIONS[content_type]}"
        (destination / filename).write_bytes(content)

        image_url = (
            f"{str(request.base_url).rstrip('/')}/uploads/{upload_folder}/{filename}"
        )

        return SuccessEnvelope(
            statusCode=201,
            data={"image_url": image_url},
        )

    return router


it_service_catalog_router = build_catalog_router(
    model=ITServiceCatalogModel,
    prefix="/it-services/catalog",
    permission_prefix="it_service_catalog",
    upload_folder="it-services",
    tag="IT Service Catalog",
)

rd_service_catalog_router = build_catalog_router(
    model=RDServiceCatalogModel,
    prefix="/rd-services/catalog",
    permission_prefix="rd_service_catalog",
    upload_folder="rd-services",
    tag="R&D Service Catalog",
)