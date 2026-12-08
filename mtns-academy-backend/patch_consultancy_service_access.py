from pathlib import Path
from datetime import datetime
import shutil

root = Path(r"C:\Projects\MTNS\mtns-academy-backend")
model_path = root / "app/modules/consultancy/infrastructure/persistence/models.py"
router_path = root / "app/modules/consultancy/api/router.py"
seed_path = root / "app/core/seed.py"
env_path = root / "alembic/env.py"
migration_path = root / "alembic/versions/c93d7e4a1b20_consultancy_service_assignments.py"

files = [model_path, router_path, seed_path, env_path]
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

for path in files:
    backup = path.with_name(path.name + f".service_access_{stamp}.bak")
    shutil.copy2(path, backup)
    print("BACKUP:", backup)

def replace_once(content, old, new, label):
    count = content.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly 1 match, found {count}")
    return content.replace(old, new, 1)

# ---------------------------------------------------------
# 1. DATABASE MODEL
# ---------------------------------------------------------
model = model_path.read_text(encoding="utf-8")

if "class ConsultancyServiceAssignmentModel" not in model:
    model = replace_once(
        model,
        "    Text,\n    func,",
        "    Text,\n    UniqueConstraint,\n    func,",
        "model UniqueConstraint import",
    )

    assignment_model = '''

class ConsultancyServiceAssignmentModel(Base):
    """Many-to-many assignment of Consultancy services to instructors."""

    __tablename__ = "consultancy_service_assignments"

    __table_args__ = (
        UniqueConstraint(
            "service_id",
            "instructor_profile_id",
            name="uq_consultancy_service_instructor",
        ),
        Index(
            "ix_consultancy_service_assignments_instructor",
            "instructor_profile_id",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("consultancy_services.id", ondelete="CASCADE"),
        nullable=False,
    )
    instructor_profile_id: Mapped[int] = mapped_column(
        ForeignKey("instructor_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    assigned_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


'''
    model = replace_once(
        model,
        "class ConsultancyRequestModel",
        assignment_model + "class ConsultancyRequestModel",
        "assignment model insertion",
    )
    model_path.write_text(model, encoding="utf-8")
    print("MODEL UPDATED")
else:
    print("MODEL ALREADY PRESENT")

# ---------------------------------------------------------
# 2. ALEMBIC MODEL REGISTRATION
# ---------------------------------------------------------
env = env_path.read_text(encoding="utf-8")
if "ConsultancyServiceAssignmentModel" not in env:
    env = replace_once(
        env,
        "    ConsultancyRequestModel,\n",
        "    ConsultancyRequestModel,\n    ConsultancyServiceAssignmentModel,\n",
        "Alembic model registration",
    )
    env_path.write_text(env, encoding="utf-8")
    print("ALEMBIC ENV UPDATED")
else:
    print("ALEMBIC ENV ALREADY UPDATED")

# ---------------------------------------------------------
# 3. RBAC PERMISSION + INSTRUCTOR ROLE
# ---------------------------------------------------------
seed = seed_path.read_text(encoding="utf-8")

if '("consultancy_service:manage_own"' not in seed:
    seed = replace_once(
        seed,
        '    ("consultancy_service:manage", "consultancy_service", "manage"),\n',
        '    ("consultancy_service:manage", "consultancy_service", "manage"),\n'
        '    ("consultancy_service:manage_own", "consultancy_service", "manage_own"),\n',
        "service manage_own permission",
    )

if '"consultancy_service:manage_own"' not in seed:
    raise RuntimeError("Permission definition missing after update")

instructor_anchor = (
    '            "consultancy_profile:manage_own",\n'
    '            "consultancy_service:list",\n'
)
if instructor_anchor in seed:
    seed = replace_once(
        seed,
        instructor_anchor,
        '            "consultancy_profile:manage_own",\n'
        '            "consultancy_service:list",\n'
        '            "consultancy_service:manage_own",\n',
        "instructor service permission",
    )
elif seed.count('"consultancy_service:manage_own"') < 2:
    raise RuntimeError("Could not locate Instructor permission list safely")

seed_path.write_text(seed, encoding="utf-8")
print("RBAC SEED UPDATED")

# ---------------------------------------------------------
# 4. ROUTER IMPORTS
# ---------------------------------------------------------
router = router_path.read_text(encoding="utf-8")

router = replace_once(
    router,
    "from app.modules.auth.api.dependencies import require_permission",
    "from app.modules.auth.api.dependencies import (\n"
    "    require_permission,\n"
    "    _has_permission,\n"
    "    get_rbac_repo,\n"
    "    get_cache_service,\n"
    ")",
    "auth dependency imports",
) if "get_rbac_repo" not in router else router

model_import_old = (
    "from app.modules.consultancy.infrastructure.persistence.models import "
    "ConsultancyServiceModel, ConsultancyRequestModel, InstructorProfileModel"
)
model_import_new = (
    "from app.modules.consultancy.infrastructure.persistence.models import "
    "ConsultancyServiceModel, ConsultancyRequestModel, InstructorProfileModel, "
    "ConsultancyServiceAssignmentModel"
)
if "ConsultancyServiceAssignmentModel" not in router:
    router = replace_once(router, model_import_old, model_import_new, "router model import")

# ---------------------------------------------------------
# 5. ASSIGNMENT SCHEMA
# ---------------------------------------------------------
if "class ConsultancyServiceAssignmentCreate" not in router:
    schema_marker = "def _consultancy_service_data(item):"
    schema_block = '''class ConsultancyServiceAssignmentCreate(BaseModel):
    instructor_profile_id: int = Field(gt=0)


'''
    router = replace_once(router, schema_marker, schema_block + schema_marker, "assignment schema")

# ---------------------------------------------------------
# 6. SERVICE ACCESS HELPER
# ---------------------------------------------------------
if "async def _assert_consultancy_service_manage_access" not in router:
    service_marker = '@router.get("/services", summary="List active Consultancy services")'
    helper = '''async def _assert_consultancy_service_manage_access(
    item,
    current_user: User,
    db,
    rbac_repo,
    cache,
):
    # Admin/Superadmin global permission bypasses ownership checks.
    if await _has_permission(
        current_user,
        "consultancy_service:manage",
        rbac_repo,
        cache,
    ):
        return

    # Instructors can always manage services they created.
    if item.created_by_user_id == current_user.id:
        return

    # Otherwise, the service must be assigned to this instructor.
    profile_id = await db.scalar(
        select(InstructorProfileModel.id).where(
            InstructorProfileModel.user_id == current_user.id
        )
    )

    if profile_id is not None:
        assignment_id = await db.scalar(
            select(ConsultancyServiceAssignmentModel.id).where(
                ConsultancyServiceAssignmentModel.service_id == item.id,
                ConsultancyServiceAssignmentModel.instructor_profile_id == profile_id,
            )
        )
        if assignment_id is not None:
            return

    raise AppException(
        code="CONSULTANCY_SERVICE_MANAGE_FORBIDDEN",
        status_code=403,
        detail="You can manage only services created by you or assigned to you.",
    )


'''
    router = replace_once(router, service_marker, helper + service_marker, "service access helper")

# ---------------------------------------------------------
# 7. CREATE / UPDATE / ARCHIVE PERMISSIONS
# ---------------------------------------------------------
router = router.replace(
    'current_user: User = Depends(require_permission("consultancy_service:manage")),\n'
    '    db=Depends(get_db),\n'
    '):\n'
    '    existing = await db.scalar(',
    'current_user: User = Depends(require_permission("consultancy_service:manage_own")),\n'
    '    db=Depends(get_db),\n'
    '):\n'
    '    existing = await db.scalar(',
    1,
)

# Update handler: replace its dependency and add access check after not-found guard.
update_old = (
    '@router.patch("/services/{service_id}", summary="Update a Consultancy service")\n'
    'async def update_consultancy_service(\n'
    '    service_id: int,\n'
    '    payload: ConsultancyServiceUpdate,\n'
    '    current_user: User = Depends(require_permission("consultancy_service:manage")),\n'
    '    db=Depends(get_db),\n'
    '):'
)
update_new = (
    '@router.patch("/services/{service_id}", summary="Update a Consultancy service")\n'
    'async def update_consultancy_service(\n'
    '    service_id: int,\n'
    '    payload: ConsultancyServiceUpdate,\n'
    '    current_user: User = Depends(require_permission("consultancy_service:manage_own")),\n'
    '    db=Depends(get_db),\n'
    '    rbac_repo=Depends(get_rbac_repo),\n'
    '    cache=Depends(get_cache_service),\n'
    '):'
)
if update_old in router:
    router = replace_once(router, update_old, update_new, "update dependency")

update_guard = (
    '    if not item:\n'
    '        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")\n\n'
    '    changes = payload.model_dump(exclude_unset=True)'
)
update_guard_new = (
    '    if not item:\n'
    '        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")\n\n'
    '    await _assert_consultancy_service_manage_access(item, current_user, db, rbac_repo, cache)\n\n'
    '    changes = payload.model_dump(exclude_unset=True)'
)
if update_guard in router:
    router = replace_once(router, update_guard, update_guard_new, "update ownership guard")

# Archive handler.
archive_old = (
    '@router.delete("/services/{service_id}", summary="Archive a Consultancy service")\n'
    'async def archive_consultancy_service(\n'
    '    service_id: int,\n'
    '    current_user: User = Depends(require_permission("consultancy_service:manage")),\n'
    '    db=Depends(get_db),\n'
    '):'
)
archive_new = (
    '@router.delete("/services/{service_id}", summary="Archive a Consultancy service")\n'
    'async def archive_consultancy_service(\n'
    '    service_id: int,\n'
    '    current_user: User = Depends(require_permission("consultancy_service:manage_own")),\n'
    '    db=Depends(get_db),\n'
    '    rbac_repo=Depends(get_rbac_repo),\n'
    '    cache=Depends(get_cache_service),\n'
    '):'
)
if archive_old in router:
    router = replace_once(router, archive_old, archive_new, "archive dependency")

archive_guard = (
    '    if not item:\n'
    '        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")\n\n'
    '    item.deleted_at = datetime.now(timezone.utc)'
)
archive_guard_new = (
    '    if not item:\n'
    '        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")\n\n'
    '    await _assert_consultancy_service_manage_access(item, current_user, db, rbac_repo, cache)\n\n'
    '    item.deleted_at = datetime.now(timezone.utc)'
)
if archive_guard in router:
    router = replace_once(router, archive_guard, archive_guard_new, "archive ownership guard")

# Add dependencies for create endpoint only if it wasn't changed.
create_marker = '@router.post("/services", status_code=201, summary="Create a Consultancy service")'
create_start = router.index(create_marker)
create_end = router.index('@router.patch("/services/{service_id}"', create_start)
create_chunk = router[create_start:create_end]
create_chunk = create_chunk.replace(
    'require_permission("consultancy_service:manage")',
    'require_permission("consultancy_service:manage_own")',
)
router = router[:create_start] + create_chunk + router[create_end:]

# ---------------------------------------------------------
# 8. MANAGEMENT LIST + ADMIN ASSIGNMENT API
# ---------------------------------------------------------
if "GUIDANCEHUB_SERVICE_ASSIGNMENT_API" not in router:
    request_marker = '@router.post("/requests", status_code=201, summary="Submit a student Consultancy request")'
    api_block = '''# ================= GUIDANCEHUB_SERVICE_ASSIGNMENT_API =================

@router.get("/services/manage", summary="List services manageable by current user")
async def list_manageable_consultancy_services(
    current_user: User = Depends(require_permission("consultancy_service:manage_own")),
    db=Depends(get_db),
    rbac_repo=Depends(get_rbac_repo),
    cache=Depends(get_cache_service),
):
    result = await db.scalars(
        select(ConsultancyServiceModel)
        .where(ConsultancyServiceModel.deleted_at.is_(None))
        .order_by(ConsultancyServiceModel.sort_order, ConsultancyServiceModel.name)
    )
    services = result.all()

    if await _has_permission(current_user, "consultancy_service:manage", rbac_repo, cache):
        visible = services
    else:
        profile_id = await db.scalar(
            select(InstructorProfileModel.id).where(
                InstructorProfileModel.user_id == current_user.id
            )
        )
        assigned_ids = set()
        if profile_id is not None:
            assigned_ids = set(
                (await db.scalars(
                    select(ConsultancyServiceAssignmentModel.service_id).where(
                        ConsultancyServiceAssignmentModel.instructor_profile_id == profile_id
                    )
                )).all()
            )
        visible = [
            item for item in services
            if item.created_by_user_id == current_user.id or item.id in assigned_ids
        ]

    return SuccessEnvelope(
        statusCode=200,
        data=[_consultancy_service_data(item) for item in visible],
    )


@router.get("/services/{service_id}/assignments", summary="List service instructor assignments")
async def list_consultancy_service_assignments(
    service_id: int,
    current_user: User = Depends(require_permission("consultancy_service:manage")),
    db=Depends(get_db),
):
    service = await db.scalar(
        select(ConsultancyServiceModel).where(
            ConsultancyServiceModel.id == service_id,
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )
    if not service:
        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")

    result = await db.execute(
        select(
            ConsultancyServiceAssignmentModel.instructor_profile_id,
            InstructorProfileModel.user_id,
            InstructorProfileModel.slug,
            InstructorProfileModel.professional_title,
        )
        .join(
            InstructorProfileModel,
            InstructorProfileModel.id == ConsultancyServiceAssignmentModel.instructor_profile_id,
        )
        .where(ConsultancyServiceAssignmentModel.service_id == service_id)
        .order_by(InstructorProfileModel.id)
    )
    items = [
        {
            "instructor_profile_id": row.instructor_profile_id,
            "user_id": row.user_id,
            "slug": row.slug,
            "professional_title": row.professional_title,
        }
        for row in result.all()
    ]
    return SuccessEnvelope(statusCode=200, data={"items": items, "total": len(items)})


@router.post("/services/{service_id}/assignments", status_code=201, summary="Assign service to instructor")
async def assign_consultancy_service(
    service_id: int,
    payload: ConsultancyServiceAssignmentCreate,
    current_user: User = Depends(require_permission("consultancy_service:manage")),
    db=Depends(get_db),
):
    service = await db.scalar(
        select(ConsultancyServiceModel).where(
            ConsultancyServiceModel.id == service_id,
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )
    if not service:
        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")

    profile = await db.scalar(
        select(InstructorProfileModel).where(
            InstructorProfileModel.id == payload.instructor_profile_id
        )
    )
    if not profile:
        raise AppException(code="INSTRUCTOR_PROFILE_NOT_FOUND", status_code=404, detail="Instructor profile not found.")

    existing = await db.scalar(
        select(ConsultancyServiceAssignmentModel).where(
            ConsultancyServiceAssignmentModel.service_id == service_id,
            ConsultancyServiceAssignmentModel.instructor_profile_id == profile.id,
        )
    )
    if existing:
        return SuccessEnvelope(
            statusCode=200,
            data={
                "assigned": True,
                "already_assigned": True,
                "service_id": service_id,
                "instructor_profile_id": profile.id,
            },
        )

    assignment = ConsultancyServiceAssignmentModel(
        service_id=service_id,
        instructor_profile_id=profile.id,
        assigned_by_user_id=current_user.id,
    )
    db.add(assignment)
    await db.flush()
    return SuccessEnvelope(
        statusCode=201,
        data={
            "assigned": True,
            "service_id": service_id,
            "instructor_profile_id": profile.id,
        },
    )


@router.delete("/services/{service_id}/assignments/{instructor_profile_id}", summary="Unassign service from instructor")
async def unassign_consultancy_service(
    service_id: int,
    instructor_profile_id: int,
    current_user: User = Depends(require_permission("consultancy_service:manage")),
    db=Depends(get_db),
):
    assignment = await db.scalar(
        select(ConsultancyServiceAssignmentModel).where(
            ConsultancyServiceAssignmentModel.service_id == service_id,
            ConsultancyServiceAssignmentModel.instructor_profile_id == instructor_profile_id,
        )
    )
    if not assignment:
        raise AppException(code="CONSULTANCY_SERVICE_ASSIGNMENT_NOT_FOUND", status_code=404, detail="Service assignment not found.")

    await db.delete(assignment)
    await db.flush()
    return SuccessEnvelope(
        statusCode=200,
        data={
            "unassigned": True,
            "service_id": service_id,
            "instructor_profile_id": instructor_profile_id,
        },
    )


'''
    router = replace_once(router, request_marker, api_block + request_marker, "service assignment endpoints")

router_path.write_text(router, encoding="utf-8")
print("ROUTER UPDATED")

# ---------------------------------------------------------
# 9. ALEMBIC MIGRATION
# ---------------------------------------------------------
if not migration_path.exists():
    migration = '''"""Add multi-instructor Consultancy service assignments.

Revision ID: c93d7e4a1b20
Revises: c82f6a91d4e0
"""

from alembic import op
import sqlalchemy as sa

revision = "c93d7e4a1b20"
down_revision = "c82f6a91d4e0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "consultancy_service_assignments",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("service_id", sa.Integer(), nullable=False),
        sa.Column("instructor_profile_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by_user_id", sa.Integer(), nullable=True),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["service_id"],
            ["consultancy_services.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["instructor_profile_id"],
            ["instructor_profiles.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_by_user_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint(
            "service_id",
            "instructor_profile_id",
            name="uq_consultancy_service_instructor",
        ),
    )
    op.create_index(
        "ix_consultancy_service_assignments_instructor",
        "consultancy_service_assignments",
        ["instructor_profile_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_consultancy_service_assignments_instructor",
        table_name="consultancy_service_assignments",
    )
    op.drop_table("consultancy_service_assignments")
'''
    migration_path.write_text(migration, encoding="utf-8")
    print("MIGRATION CREATED:", migration_path)
else:
    print("MIGRATION FILE ALREADY EXISTS")

print("\\nPATCH COMPLETE. No existing records or tables were deleted.")
