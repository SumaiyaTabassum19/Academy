import asyncio
import json
from pathlib import Path

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.modules.it_services.infrastructure.persistence.catalog_models import (
    ITServiceCatalogModel,
    RDServiceCatalogModel,
)


SEED_FILE = Path(__file__).resolve().parents[1] / "service-catalog-seed.json"


def validate(data: dict) -> None:
    if len(data.get("it", [])) != 10:
        raise ValueError("Expected exactly 10 IT catalog entries.")
    if len(data.get("rd", [])) != 19:
        raise ValueError("Expected exactly 19 R&D catalog entries.")

    for key in ("it", "rd"):
        slugs = [item["slug"] for item in data[key]]
        if len(slugs) != len(set(slugs)):
            raise ValueError(f"Duplicate slug found in {key} catalog.")

    all_slugs = [item["slug"] for key in ("it", "rd") for item in data[key]]
    if len(all_slugs) != len(set(all_slugs)):
        raise ValueError("A slug is duplicated across IT and R&D catalogs.")


def make_record(model, item: dict, sort_order: int):
    return model(
        slug=item["slug"],
        title=item["title"],
        short_title=item["shortTitle"],
        category=item["category"],
        summary=item["summary"],
        description=item["description"],
        ideal_for=item["idealFor"],
        deliverables=item["deliverables"],
        technologies=item["technologies"],
        price=None,
        image_url=None,
        is_available=True,
        sort_order=sort_order,
    )


async def main() -> None:
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    validate(data)

    inserted = {"IT": 0, "R&D": 0}
    skipped = {"IT": 0, "R&D": 0}

    async with AsyncSessionLocal() as session:
        try:
            for label, key, model in (
                ("IT", "it", ITServiceCatalogModel),
                ("R&D", "rd", RDServiceCatalogModel),
            ):
                for index, item in enumerate(data[key], start=1):
                    existing = await session.scalar(
                        select(model).where(model.slug == item["slug"])
                    )

                    if existing is not None:
                        skipped[label] += 1
                        continue

                    session.add(make_record(model, item, index))
                    inserted[label] += 1

            await session.commit()

        except Exception:
            await session.rollback()
            raise

    print("Service catalog seed completed.")
    print(f"IT: inserted={inserted['IT']}, skipped={skipped['IT']}")
    print(f"R&D: inserted={inserted['R&D']}, skipped={skipped['R&D']}")
    print(f"Total inserted: {sum(inserted.values())}")
    print(f"Total skipped: {sum(skipped.values())}")


if __name__ == "__main__":
    asyncio.run(main())