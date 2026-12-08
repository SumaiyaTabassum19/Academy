import asyncio
import os
from logging.config import fileConfig

# Load environment variables from .env file
from dotenv import load_dotenv
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Import your Base so Alembic can detect your models
from app.core.database import Base

# All models here for Alembic to detect. Import your models here.
# Every model must be listed: a missing import leaves its table out of
# Base.metadata, and --autogenerate then emits a DROP TABLE for it.
from app.modules.announcement.infrastructure.persistence.models import AnnouncementModel  # noqa: F401
from app.modules.blog.infrastructure.persistence.models import (  # noqa: F401
    BlogCategoryModel,
    BlogPostModel,
    blog_post_category_map,
)
from app.modules.counseling.infrastructure.persistence.models import (  # noqa: F401
    CounselingBookingModel,
    CounselingBookingMessageModel,
    CounselingPackageModel,
    CounselingSlotModel,
)
from app.modules.course.infrastructure.persistence.models import (
    CourseInstructorAssignmentModel,
    CourseModel,
    CoursePriceModel,
    CourseTeachingAssistantAssignmentModel,
)  # noqa: F401
from app.modules.course_category.infrastructure.persistence.models import CourseCategoryModel  # noqa: F401
from app.modules.course.infrastructure.persistence.review_model import CourseReviewModel  # noqa: F401
from app.modules.course.infrastructure.persistence.question_model import CourseQuestionModel  # noqa: F401
from app.modules.course.infrastructure.persistence.reply_model import CourseQuestionReplyModel  # noqa: F401
from app.modules.course_enrollment.infrastructure.persistence.models import (  # noqa: F401
    CourseEnrollmentModel,
    LessonProgressModel,
)
from app.modules.consultancy.infrastructure.persistence.models import (
    InstructorProfileModel,
    ConsultancyServiceModel,
    ConsultancyRequestModel,
    ConsultancyServiceAssignmentModel,
    ConsultancyRequestMessageModel,
)
from app.modules.guest_course_order.infrastructure.persistence.models import GuestCourseOrderModel  # noqa: F401
from app.modules.notification.infrastructure.persistence.models import NotificationModel  # noqa: F401
from app.modules.email.infrastructure.persistence.models import EmailDeliveryLogModel, EmailProviderConfigModel  # noqa: F401
from app.modules.otp.infrastructure.persistence.models import OtpModel  # noqa: F401
from app.modules.payment.infrastructure.persistence.models import (  # noqa: F401
    PaymentEventModel,
    PaymentModel,
    RefundModel,
)
from app.modules.rbac.infrastructure.persistence.models import (  # noqa: F401
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    UserRoleModel,
)
from app.modules.scholarship.infrastructure.persistence.models import ScholarshipApplicationModel, ScholarshipModel  # noqa: F401
from app.modules.session.infrastructure.persistence.models import UserSessionModel  # noqa: F401
from app.modules.user.infrastructure.persistence.models import UserModel  # noqa: F401

load_dotenv()

# Alembic Config object
config = context.config

# Set the SQLAlchemy URL from the environment variable
database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("DATABASE_URL environment variable is not set. Check your .env file.")

# SETTING THE MAIN ASYNC DB URL
config.set_main_option("sqlalchemy.url", database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# MetaData target for 'autogenerate'
from app.modules.it_services.infrastructure.persistence.catalog_models import ITServiceCatalogModel, RDServiceCatalogModel  # noqa: F401
from app.modules.it_services.infrastructure.persistence.models import (
    ITServiceRequestModel,
    ITServiceProjectModel,
    ITServiceMilestoneModel,
)
from app.modules.it_services.infrastructure.persistence.quotation_models import ITServiceTrackingTokenModel, ITServiceQuotationModel, ITServicePaymentModel, ITServicePaymentProofModel
from app.modules.rd_services.infrastructure.persistence.models import (
    RDServiceRequestModel,
    RDServiceTrackingTokenModel,
    RDServiceQuotationModel,
    RDServicePaymentModel,
    RDServicePaymentProofModel,
    RDServiceProjectModel,
    RDServiceMilestoneModel,
)

import app.modules.service_deliverables.infrastructure.persistence.models

from app.modules.course.infrastructure.persistence.video_models import CourseVideoAssetModel  # noqa: F401

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url, target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"}
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode (async)."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    """Wrapper to run async migrations."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()






