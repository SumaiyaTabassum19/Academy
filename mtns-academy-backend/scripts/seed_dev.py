"""Development seed data.

Populates every module with enough rows to exercise each feature by hand: all
user statuses and roles, a category tree, courses in every lifecycle state,
priced and free enrollments, payments in every terminal and non-terminal state
with their events and refunds, announcements across all scopes, a blog with
scheduled and archived posts, counseling slots and bookings in every status,
notifications on every channel, live and revoked sessions, and OTPs.

Writes through the repositories rather than raw SQL so the rows match what the
use cases would have produced. Idempotent: re-running skips anything already
present. `--reset` clears the seeded tables first, leaving the RBAC catalogue
and the superuser alone since application startup owns those.

    docker compose -f docker-compose.dev.yml exec api python -m scripts.seed_dev
    docker compose -f docker-compose.dev.yml exec api python -m scripts.seed_dev --reset
"""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.hasher import get_password_hash
from app.core.money import Currency
from app.core.pagination import PaginationParams
from app.core.slugify import slugify
from app.modules.announcement.domain.entities import Announcement, AnnouncementScope
from app.modules.announcement.infrastructure.persistence.repository import SQLAlchemyAnnouncementRepository
from app.modules.blog.domain.entities import BlogCategory, BlogPost
from app.modules.blog.infrastructure.persistence.repository import (
    SQLAlchemyBlogCategoryRepository,
    SQLAlchemyBlogPostRepository,
)
from app.modules.counseling.domain.entities import CounselingBooking, CounselingSlot
from app.modules.counseling.infrastructure.persistence.repository import (
    SQLAlchemyCounselingBookingRepository,
    SQLAlchemyCounselingSlotRepository,
)
from app.modules.course.domain.entities import Course, CoursePrice
from app.modules.course.infrastructure.persistence.repository import (
    SQLAlchemyCoursePriceRepository,
    SQLAlchemyCourseRepository,
)
from app.modules.course_category.domain.entities import CourseCategory, CourseCategoryType
from app.modules.course_category.infrastructure.persistence.repository import SQLAlchemyCourseCategoryRepository
from app.modules.course_enrollment.domain.entities import (
    CourseEnrollment,
    EnrollmentStatus,
    LessonProgress,
    LessonProgressStatus,
    PaymentType,
)
from app.modules.course_enrollment.domain.entities import PaymentStatus as EnrollmentPaymentStatus
from app.modules.course_enrollment.infrastructure.persistence.repository import (
    SQLAlchemyCourseEnrollmentRepository,
    SQLAlchemyLessonProgressRepository,
)
from app.modules.notification.domain.entities import Notification, NotificationChannel
from app.modules.notification.infrastructure.persistence.repository import SQLAlchemyNotificationRepository
from app.modules.otp.domain.entities import OneTimePassword
from app.modules.otp.domain.value_objects import OtpType
from app.modules.otp.infrastructure.persistence.repository import SQLAlchemyOtpRepository
from app.modules.payment.domain.entities import Payment, PaymentEvent, PaymentEventSource, PaymentProvider, Refund
from app.modules.payment.infrastructure.persistence.repository import (
    SQLAlchemyPaymentEventRepository,
    SQLAlchemyPaymentRepository,
    SQLAlchemyRefundRepository,
)
from app.modules.rbac.infrastructure.persistence.repository import SQLAlchemyRbacRepository
from app.modules.session.domain.entities import RevocationReason, UserSession
from app.modules.session.infrastructure.persistence.repository import SQLAlchemySessionRepository
from app.modules.user.domain.entities import User, UserStatus
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber
from app.modules.user.infrastructure.persistence.repository import SQLAlchemyUserRepository

# Every seeded account shares this password. It satisfies PlainPassword's rules
# (8+ chars, an uppercase, a special character) so these accounts can also be
# used to exercise password change and reset.
JsonDict = dict[str, object]

DEMO_PASSWORD = "Password123!"
DEMO_OTP_CODE = "123456"

NOW = datetime.now(UTC)

# Tables the seeder owns. `permissions`, `roles` and the superuser are excluded:
# application startup seeds those, and it only runs once per boot.
_RESET_TABLES = (
    "course_lesson_progress",
    "course_enrollments",
    "payment_events",
    "refunds",
    "payments",
    "announcements",
    "blog_post_category_map",
    "blog_posts",
    "blog_categories",
    "counseling_bookings",
    "counseling_slots",
    "notifications",
    "user_sessions",
    "otps",
    "course_category_map",
    "course_prices",
    "courses",
    "course_categories",
)


@dataclass
class SeedCourse:
    key: str
    name: str
    categories: list[str]
    instructor: str
    description: str
    content: JsonDict
    duration: int
    publish: bool
    ta: str | None = None
    archive: bool = False


@dataclass
class SeedUser:
    key: str
    email: str
    username: str
    first_name: str
    last_name: str
    phone: str
    role: str
    status: UserStatus = UserStatus.ACTIVE
    two_factor_enabled: bool = False
    soft_deleted: bool = False


# One account per role, plus students covering every UserStatus so the admin
# user list has something to filter on.
SEED_USERS: list[SeedUser] = [
    SeedUser("instructor1", "instructor1@mtns.dev", "instructor1", "Nadia", "Rahman", "+8801700000001", "instructor"),
    SeedUser(
        "instructor2", "instructor2@mtns.dev", "instructor2", "Imran", "Chowdhury", "+8801700000002", "instructor"
    ),
    SeedUser("ta1", "ta1@mtns.dev", "ta1", "Sadia", "Islam", "+8801700000003", "teaching_assistant"),
    SeedUser("moderator1", "moderator1@mtns.dev", "moderator1", "Rafiq", "Hasan", "+8801700000004", "moderator"),
    SeedUser("admin1", "admin1@mtns.dev", "admin1", "Tanvir", "Ahmed", "+8801700000005", "admin"),
    SeedUser("student1", "student1@mtns.dev", "student1", "Arif", "Mahmud", "+8801800000001", "student"),
    SeedUser("student2", "student2@mtns.dev", "student2", "Mitu", "Akter", "+8801800000002", "student"),
    SeedUser("student3", "student3@mtns.dev", "student3", "Joy", "Barua", "+8801800000003", "student"),
    SeedUser(
        "student4",
        "student4@mtns.dev",
        "student4",
        "Nusrat",
        "Jahan",
        "+8801800000004",
        "student",
        two_factor_enabled=True,
    ),
    SeedUser(
        "student5",
        "student5@mtns.dev",
        "student5",
        "Sabbir",
        "Khan",
        "+8801800000005",
        "student",
        status=UserStatus.PENDING_VERIFICATION,
    ),
    SeedUser(
        "student6",
        "student6@mtns.dev",
        "student6",
        "Rumana",
        "Sultana",
        "+8801800000006",
        "student",
        status=UserStatus.SUSPENDED,
    ),
    SeedUser(
        "student7",
        "student7@mtns.dev",
        "student7",
        "Fahim",
        "Reza",
        "+8801800000007",
        "student",
        status=UserStatus.INACTIVE,
        soft_deleted=True,
    ),
]


def _curriculum(module_count: int, classes_per_module: int, prefix: str) -> JsonDict:
    """A curriculum shaped like CreateCourseRequest's `curriculum` field.

    Class ids double as lesson progress and playback keys, so they are stable
    strings rather than positions.
    """
    modules: list[JsonDict] = []
    for m in range(1, module_count + 1):
        classes: list[JsonDict] = []
        for c in range(1, classes_per_module + 1):
            classes.append(
                {
                    "id": f"{prefix}-m{m}-c{c}",
                    "title": f"Lesson {m}.{c}",
                    "order": c,
                    "video_url": f"https://cdn.mtnsacademy.dev/{prefix}/m{m}/c{c}.mp4",
                    "topics": [
                        {"id": f"{prefix}-m{m}-c{c}-t1", "title": f"Topic {m}.{c}.1", "order": 1},
                        {"id": f"{prefix}-m{m}-c{c}-t2", "title": f"Topic {m}.{c}.2", "order": 2},
                    ],
                }
            )
        modules.append({"id": f"{prefix}-m{m}", "title": f"Module {m}", "order": m, "classes": classes})
    return {"modules": modules}


async def _reset(session: AsyncSession) -> None:
    await session.execute(text(f"TRUNCATE {', '.join(_RESET_TABLES)} RESTART IDENTITY CASCADE"))
    await session.execute(
        text("DELETE FROM user_roles WHERE user_id IN (SELECT id FROM users WHERE is_superuser = false)")
    )
    await session.execute(text("DELETE FROM users WHERE is_superuser = false"))
    await session.commit()
    print("  reset: cleared seeded tables")


async def seed(reset: bool = False) -> None:
    async with AsyncSessionLocal() as session:
        if reset:
            await _reset(session)

        user_repo = SQLAlchemyUserRepository(session)
        rbac_repo = SQLAlchemyRbacRepository(session)
        category_repo = SQLAlchemyCourseCategoryRepository(session)
        course_repo = SQLAlchemyCourseRepository(session)
        price_repo = SQLAlchemyCoursePriceRepository(session)
        enrollment_repo = SQLAlchemyCourseEnrollmentRepository(session)
        progress_repo = SQLAlchemyLessonProgressRepository(session)
        payment_repo = SQLAlchemyPaymentRepository(session)
        event_repo = SQLAlchemyPaymentEventRepository(session)
        refund_repo = SQLAlchemyRefundRepository(session)
        announcement_repo = SQLAlchemyAnnouncementRepository(session)
        blog_cat_repo = SQLAlchemyBlogCategoryRepository(session)
        blog_post_repo = SQLAlchemyBlogPostRepository(session)
        slot_repo = SQLAlchemyCounselingSlotRepository(session)
        booking_repo = SQLAlchemyCounselingBookingRepository(session)
        notification_repo = SQLAlchemyNotificationRepository(session)
        session_repo = SQLAlchemySessionRepository(session)
        otp_repo = SQLAlchemyOtpRepository(session)

        # ------------------------------------------------------------------
        # Users and role assignments
        # ------------------------------------------------------------------
        # Argon2 is deliberately slow. Every demo account shares one password,
        # so hash it once instead of once per user.
        password_hash = get_password_hash(DEMO_PASSWORD)
        users: dict[str, User] = {}

        for user_spec in SEED_USERS:
            existing_user = await user_repo.get_by_email(Email(user_spec.email))
            if existing_user:
                users[user_spec.key] = existing_user
                continue
            user = User(
                email=Email(user_spec.email),
                hashed_password=HashedPassword(password_hash),
                phone_number=PhoneNumber(user_spec.phone),
                username=user_spec.username,
                first_name=user_spec.first_name,
                last_name=user_spec.last_name,
                status=user_spec.status,
                two_factor_enabled=user_spec.two_factor_enabled,
            )
            if user_spec.soft_deleted:
                user.soft_delete(NOW - timedelta(days=3))
            users[user_spec.key] = await user_repo.create(user)

        for user_spec in SEED_USERS:
            role = await rbac_repo.get_role_by_name(user_spec.role)
            user_id = users[user_spec.key].id
            if role and role.id and user_id:
                await rbac_repo.assign_role_to_user(user_id, role.id)
        await session.commit()
        print(f"  users: {len(users)}")

        def uid(key: str) -> int:
            user_id = users[key].id
            assert user_id is not None
            return user_id

        # ------------------------------------------------------------------
        # Course categories — two roots with children, covering both types
        # ------------------------------------------------------------------
        category_specs = [
            ("Academic", CourseCategoryType.ACADEMIC, None, "School and university syllabus courses."),
            ("HSC", CourseCategoryType.ACADEMIC, "Academic", "Higher Secondary Certificate preparation."),
            ("Admission", CourseCategoryType.ACADEMIC, "Academic", "University admission test preparation."),
            ("Professional", CourseCategoryType.PROFESSIONAL, None, "Career and skills courses."),
            ("Software Engineering", CourseCategoryType.PROFESSIONAL, "Professional", "Programming and engineering."),
            ("Data Science", CourseCategoryType.PROFESSIONAL, "Professional", "Analytics and machine learning."),
        ]
        categories: dict[str, CourseCategory] = {}
        for name, ctype, parent, description in category_specs:
            existing_cat = await category_repo.get_by_name(name)
            if existing_cat:
                categories[name] = existing_cat
                continue
            parent_id = categories[parent].id if parent else None
            categories[name] = await category_repo.create(
                CourseCategory(name=name, slug=slugify(name), type=ctype, description=description, parent_id=parent_id)
            )
        await session.commit()
        print(f"  course categories: {len(categories)}")

        def cid(name: str) -> int:
            category_id = categories[name].id
            assert category_id is not None
            return category_id

        # ------------------------------------------------------------------
        # Courses — one per lifecycle state
        # ------------------------------------------------------------------
        course_specs = [
            SeedCourse(
                key="physics",
                name="HSC Physics Crash Course",
                categories=["HSC"],
                instructor="instructor1",
                description="Every HSC physics chapter condensed into eight weeks.",
                content=_curriculum(3, 3, "phy"),
                duration=1200,
                publish=True,
            ),
            SeedCourse(
                key="intro",
                name="Free Intro to Programming",
                categories=["Software Engineering"],
                instructor="instructor2",
                description="A free on-ramp to writing your first program.",
                content=_curriculum(2, 2, "intro"),
                duration=300,
                publish=True,
            ),
            SeedCourse(
                key="datasci",
                name="Advanced Data Science with Python",
                categories=["Data Science", "Software Engineering"],
                instructor="instructor2",
                ta="ta1",
                description="Pandas, scikit-learn and a capstone project.",
                content=_curriculum(4, 3, "ds"),
                duration=2400,
                publish=True,
            ),
            SeedCourse(
                key="admission",
                name="University Admission Maths",
                categories=["Admission"],
                instructor="instructor1",
                description="Still being written — exercises the draft state.",
                content=_curriculum(1, 2, "adm"),
                duration=600,
                publish=False,
            ),
            SeedCourse(
                key="legacy",
                name="Legacy Web Development",
                categories=["Software Engineering"],
                instructor="instructor2",
                description="Retired course — exercises the archived state.",
                content=_curriculum(1, 1, "leg"),
                duration=400,
                publish=True,
                archive=True,
            ),
        ]

        courses: dict[str, Course] = {}
        for course_spec in course_specs:
            slug = slugify(course_spec.name)
            existing_course = await course_repo.get_by_slug(slug)
            if existing_course:
                courses[course_spec.key] = existing_course
                continue
            course = Course(
                name=course_spec.name,
                slug=slug,
                category_ids=[cid(c) for c in course_spec.categories],
                category_names=list(course_spec.categories),
                description=course_spec.description,
                instructor=uid(course_spec.instructor),
                created_by=uid(course_spec.instructor),
                teaching_assistant=uid(course_spec.ta) if course_spec.ta else None,
                content=course_spec.content,
                duration=course_spec.duration,
                demo_video_url=f"https://cdn.mtnsacademy.dev/{course_spec.key}/demo.mp4",
                meta={"level": "beginner", "language": "bn"},
            )
            if course_spec.publish:
                course.publish()
            if course_spec.archive:
                course.archive()
            courses[course_spec.key] = await course_repo.create(course)
        await session.commit()
        print(f"  courses: {len(courses)}")

        def course_id(key: str) -> int:
            value = courses[key].id
            assert value is not None
            return value

        # ------------------------------------------------------------------
        # Prices. The physics course gets a superseded row first so the price
        # history has something in it.
        # ------------------------------------------------------------------
        prices: dict[str, CoursePrice] = {}
        if not await price_repo.get_active_for_course(course_id("physics")):
            await price_repo.supersede(
                course_id("physics"), CoursePrice(course_id=course_id("physics"), actual_price=Decimal("4000.00"))
            )
            prices["physics"] = await price_repo.supersede(
                course_id("physics"),
                CoursePrice(
                    course_id=course_id("physics"),
                    actual_price=Decimal("5000.00"),
                    discount_price=Decimal("4500.00"),
                    vat_percent=Decimal("5.00"),
                ),
            )
        else:
            prices["physics"] = await price_repo.get_active_for_course(course_id("physics"))  # type: ignore[assignment]

        price_specs = {
            "intro": CoursePrice(course_id=course_id("intro"), actual_price=Decimal("0.00")),
            "datasci": CoursePrice(
                course_id=course_id("datasci"),
                actual_price=Decimal("12000.00"),
                discount_price=Decimal("9000.00"),
                vat_percent=Decimal("15.00"),
                tax_percent=Decimal("5.00"),
                service_charge=Decimal("100.00"),
            ),
            "admission": CoursePrice(course_id=course_id("admission"), actual_price=Decimal("3000.00")),
            "legacy": CoursePrice(
                course_id=course_id("legacy"), actual_price=Decimal("2500.00"), currency=Currency.USD
            ),
        }
        for key, price in price_specs.items():
            active = await price_repo.get_active_for_course(course_id(key))
            prices[key] = active or await price_repo.supersede(course_id(key), price)
        await session.commit()
        print(f"  course prices: {len(prices)} active (+1 superseded)")

        # ------------------------------------------------------------------
        # Enrollments — every status combination worth clicking through
        # ------------------------------------------------------------------
        enrollment_specs: list[tuple[str, str, str, EnrollmentStatus, EnrollmentPaymentStatus, PaymentType]] = [
            ("student1", "physics", "e1", EnrollmentStatus.ACTIVE, EnrollmentPaymentStatus.PAID, PaymentType.PAID),
            ("student2", "physics", "e2", EnrollmentStatus.PENDING, EnrollmentPaymentStatus.PENDING, PaymentType.PAID),
            (
                "student3",
                "physics",
                "e3",
                EnrollmentStatus.CANCELLED,
                EnrollmentPaymentStatus.REFUNDED,
                PaymentType.PAID,
            ),
            ("student6", "physics", "e4", EnrollmentStatus.PENDING, EnrollmentPaymentStatus.PENDING, PaymentType.PAID),
            ("student1", "intro", "e5", EnrollmentStatus.ACTIVE, EnrollmentPaymentStatus.PAID, PaymentType.FREE),
            ("student5", "intro", "e6", EnrollmentStatus.COMPLETED, EnrollmentPaymentStatus.PAID, PaymentType.FREE),
            ("student2", "datasci", "e7", EnrollmentStatus.ACTIVE, EnrollmentPaymentStatus.PAID, PaymentType.PAID),
            (
                "student3",
                "datasci",
                "e8",
                EnrollmentStatus.ACTIVE,
                EnrollmentPaymentStatus.PENDING,
                PaymentType.PARTIAL,
            ),
            ("student4", "datasci", "e9", EnrollmentStatus.PENDING, EnrollmentPaymentStatus.FAILED, PaymentType.PAID),
        ]

        enrollments: dict[str, CourseEnrollment] = {}
        for student_key, course_key, ekey, estatus, pstatus, ptype in enrollment_specs:
            found = await enrollment_repo.get_by_course_and_student(course_id(course_key), uid(student_key))
            if found:
                enrollments[ekey] = found
                continue
            price = prices[course_key]
            breakdown = price.breakdown()
            enrollment = CourseEnrollment(
                course_id=course_id(course_key),
                student_id=uid(student_key),
                enrollment_status=estatus,
                payment_status=pstatus,
                payment_type=ptype,
                promo_used="EARLYBIRD10" if ekey == "e7" else None,
                price_id=price.id,
                currency=breakdown.currency.value,
                unit_price=breakdown.unit_price,
                discount_amount=breakdown.discount_amount,
                vat_amount=breakdown.vat_amount,
                tax_amount=breakdown.tax_amount,
                service_charge_amount=breakdown.service_charge_amount,
                total_amount=breakdown.total_amount,
                expires_at=NOW + timedelta(days=365),
            )
            enrollments[ekey] = await enrollment_repo.create(enrollment)
        await session.commit()
        print(f"  enrollments: {len(enrollments)}")

        # ------------------------------------------------------------------
        # Lesson progress — a partly finished course and a finished one
        # ------------------------------------------------------------------
        progress_rows = 0
        physics_keys = [f"phy-m{m}-c{c}" for m in range(1, 4) for c in range(1, 4)]
        e1_id = enrollments["e1"].id
        assert e1_id is not None
        for index, lesson_key in enumerate(physics_keys):
            if index < 4:
                status = LessonProgressStatus.COMPLETED
            elif index == 4:
                status = LessonProgressStatus.IN_PROGRESS
            else:
                status = LessonProgressStatus.NOT_STARTED
            progress = LessonProgress(enrollment_id=e1_id, lesson_key=lesson_key, status=status)
            if status is LessonProgressStatus.COMPLETED:
                progress.completed_at = NOW - timedelta(days=len(physics_keys) - index)
            await progress_repo.upsert(progress)
            progress_rows += 1

        e6_id = enrollments["e6"].id
        assert e6_id is not None
        for lesson_key in [f"intro-m{m}-c{c}" for m in range(1, 3) for c in range(1, 3)]:
            await progress_repo.upsert(
                LessonProgress(
                    enrollment_id=e6_id,
                    lesson_key=lesson_key,
                    status=LessonProgressStatus.COMPLETED,
                    completed_at=NOW - timedelta(days=2),
                )
            )
            progress_rows += 1
        await session.commit()
        print(f"  lesson progress: {progress_rows}")

        # ------------------------------------------------------------------
        # Payments — every status the state machine can reach, plus the
        # gateway events and refunds that produced them
        # ------------------------------------------------------------------
        async def make_payment(
            ref: str,
            enrollment_key: str,
            user_key: str,
            amount: Decimal,
            provider: PaymentProvider,
            currency: Currency = Currency.BDT,
        ) -> Payment | None:
            if await payment_repo.get_by_merchant_ref(ref):
                return None
            enrollment_id = enrollments[enrollment_key].id
            assert enrollment_id is not None
            return await payment_repo.create(
                Payment(
                    enrollment_id=enrollment_id,
                    user_id=uid(user_key),
                    provider=provider,
                    amount=amount,
                    currency=currency,
                    idempotency_key=f"idem-{ref}",
                    merchant_ref=ref,
                    redirect_url=f"https://sandbox.{provider.value}.dev/pay/{ref}",
                )
            )

        async def record_event(
            payment: Payment, event_type: str, source: PaymentEventSource, valid: bool = True
        ) -> None:
            payment_id = payment.id
            assert payment_id is not None
            await event_repo.record(
                PaymentEvent(
                    payment_id=payment_id,
                    source=source,
                    provider=payment.provider,
                    event_type=event_type,
                    signature_valid=valid,
                    provider_event_id=f"evt-{payment.merchant_ref}-{event_type}",
                    payload={"merchant_ref": payment.merchant_ref, "status": event_type},
                    received_at=NOW,
                )
            )

        payment_count = 0
        refund_count = 0

        succeeded = await make_payment("MTNS-SEED-0001", "e1", "student1", Decimal("4725.00"), PaymentProvider.BKASH)
        if succeeded:
            succeeded.mark_succeeded("bkash-txn-0001", {"gateway": "bkash", "code": "0000"})
            await payment_repo.update(succeeded)
            await record_event(succeeded, "succeeded", PaymentEventSource.WEBHOOK)
            payment_count += 1

        pending = await make_payment("MTNS-SEED-0002", "e8", "student3", Decimal("5000.00"), PaymentProvider.NAGAD)
        if pending:
            pending.mark_pending("nagad-txn-0002")
            await payment_repo.update(pending)
            await record_event(pending, "pending", PaymentEventSource.CALLBACK)
            payment_count += 1

        initiated = await make_payment(
            "MTNS-SEED-0003", "e2", "student2", Decimal("4725.00"), PaymentProvider.SSLCOMMERZ
        )
        if initiated:
            payment_count += 1

        failed = await make_payment("MTNS-SEED-0004", "e9", "student4", Decimal("10465.00"), PaymentProvider.SSLCOMMERZ)
        if failed:
            failed.mark_failed("INSUFFICIENT_FUNDS", "Card declined by issuer.", {"gateway": "sslcommerz"})
            await payment_repo.update(failed)
            await record_event(failed, "failed", PaymentEventSource.WEBHOOK)
            payment_count += 1

        cancelled = await make_payment("MTNS-SEED-0005", "e2", "student2", Decimal("4725.00"), PaymentProvider.ROCKET)
        if cancelled:
            cancelled.mark_cancelled()
            await payment_repo.update(cancelled)
            await record_event(cancelled, "cancelled", PaymentEventSource.CALLBACK)
            payment_count += 1

        expired = await make_payment("MTNS-SEED-0006", "e4", "student6", Decimal("4725.00"), PaymentProvider.BKASH)
        if expired:
            expired.mark_expired()
            await payment_repo.update(expired)
            await record_event(expired, "expired", PaymentEventSource.POLL)
            payment_count += 1

        refunded = await make_payment("MTNS-SEED-0007", "e3", "student3", Decimal("4725.00"), PaymentProvider.BKASH)
        if refunded:
            refunded.mark_succeeded("bkash-txn-0007", {"gateway": "bkash", "code": "0000"})
            await payment_repo.update(refunded)
            await record_event(refunded, "succeeded", PaymentEventSource.WEBHOOK)
            refund = await refund_repo.create(
                Refund(
                    payment_id=refunded.id,  # type: ignore[arg-type]
                    amount=Decimal("4725.00"),
                    requested_by=uid("student3"),
                    reason="Student withdrew from the course.",
                    approved_by=uid("admin1"),
                )
            )
            refund.mark_succeeded("bkash-refund-0007")
            await refund_repo.update(refund)
            refunded.apply_refund(Decimal("4725.00"))
            await payment_repo.update(refunded)
            payment_count += 1
            refund_count += 1

        partial = await make_payment(
            "MTNS-SEED-0008", "e7", "student2", Decimal("10465.00"), PaymentProvider.SSLCOMMERZ
        )
        if partial:
            partial.mark_succeeded("ssl-txn-0008", {"gateway": "sslcommerz", "status": "VALID"})
            await payment_repo.update(partial)
            await record_event(partial, "succeeded", PaymentEventSource.WEBHOOK)
            part_refund = await refund_repo.create(
                Refund(
                    payment_id=partial.id,  # type: ignore[arg-type]
                    amount=Decimal("2000.00"),
                    requested_by=uid("student2"),
                    reason="Partial refund for the modules not delivered.",
                    approved_by=uid("admin1"),
                )
            )
            part_refund.mark_succeeded("ssl-refund-0008")
            await refund_repo.update(part_refund)
            partial.apply_refund(Decimal("2000.00"))
            await payment_repo.update(partial)
            # A second refund left in `requested` so the approval queue is not empty.
            await refund_repo.create(
                Refund(
                    payment_id=partial.id,  # type: ignore[arg-type]
                    amount=Decimal("500.00"),
                    requested_by=uid("student2"),
                    reason="Awaiting review.",
                )
            )
            payment_count += 1
            refund_count += 2

        manual = await make_payment(
            "MTNS-SEED-0009", "e8", "student3", Decimal("2500.00"), PaymentProvider.MANUAL, currency=Currency.USD
        )
        if manual:
            await record_event(manual, "recorded", PaymentEventSource.ADMIN, valid=False)
            payment_count += 1

        await session.commit()
        print(f"  payments: {payment_count} (refunds: {refund_count})")

        # ------------------------------------------------------------------
        # Announcements — every scope crossed with every status
        # ------------------------------------------------------------------
        announcement_specs: list[tuple[str, str, AnnouncementScope, str | None, str]] = [
            (
                "Winter term registration is open",
                "Enrolment for the winter term closes on the 20th.",
                AnnouncementScope.GLOBAL,
                None,
                "published",
            ),
            (
                "Site maintenance this Friday",
                "The platform will be read-only from 02:00 to 04:00.",
                AnnouncementScope.GLOBAL,
                None,
                "draft",
            ),
            (
                "Physics: extra problem session",
                "An extra session covering rotational dynamics has been added.",
                AnnouncementScope.COURSE_ONLY,
                "physics",
                "published",
            ),
            (
                "Data Science capstone briefing",
                "Capstone requirements will be published next week.",
                AnnouncementScope.COURSE_ONLY,
                "datasci",
                "scheduled",
            ),
            (
                "New certificates are live",
                "Completed courses now issue a downloadable certificate.",
                AnnouncementScope.STUDENT_DASHBOARD,
                None,
                "published",
            ),
            (
                "Refund queue needs review",
                "Nine refunds are awaiting approval.",
                AnnouncementScope.ADMIN_DASHBOARD,
                None,
                "published",
            ),
        ]
        announcement_count = 0
        existing_announcements, _ = await announcement_repo.list_all(pagination=PaginationParams(offset=0, limit=100))
        existing_titles = {a.title for a in existing_announcements}
        for title, body, scope, scoped_course, publish_state in announcement_specs:
            if title in existing_titles:
                continue
            announcement = Announcement(
                title=title,
                body=body,
                scope=scope,
                course_id=course_id(scoped_course) if scoped_course else None,
                announcer_id=uid("moderator1"),
            )
            announcement.validate_scope()
            if publish_state == "published":
                announcement.publish()
            elif publish_state == "scheduled":
                announcement.schedule(NOW + timedelta(days=5))
            await announcement_repo.create(announcement)
            announcement_count += 1
        await session.commit()
        print(f"  announcements: {announcement_count}")

        # ------------------------------------------------------------------
        # Blog — a category tree and posts in every status
        # ------------------------------------------------------------------
        blog_category_specs = [
            ("Study Tips", None, "How to study effectively."),
            ("Exam Prep", "Study Tips", "Getting ready for exam day."),
            ("Career", None, "Life after the certificate."),
        ]
        blog_categories: dict[str, BlogCategory] = {}
        for name, parent, description in blog_category_specs:
            found_cat = await blog_cat_repo.get_by_name(name)
            if found_cat:
                blog_categories[name] = found_cat
                continue
            blog_categories[name] = await blog_cat_repo.create(
                BlogCategory(
                    name=name,
                    slug=slugify(name),
                    description=description,
                    parent_id=blog_categories[parent].id if parent else None,
                )
            )
        await session.commit()

        blog_post_specs: list[tuple[str, str, list[str], str, int]] = [
            (
                "Five ways to revise physics without burning out",
                "published",
                ["Study Tips", "Exam Prep"],
                "Spaced repetition beats re-reading, and here is how to run it.",
                412,
            ),
            (
                "What to expect on admission test day",
                "published",
                ["Exam Prep"],
                "A walkthrough of the schedule, the rules, and what to bring.",
                178,
            ),
            (
                "Choosing between data science and software engineering",
                "scheduled",
                ["Career"],
                "Two roads out of the same course catalogue.",
                0,
            ),
            ("Draft: our teaching philosophy", "draft", [], "Notes towards a longer piece on how we build courses.", 0),
            (
                "Our 2024 curriculum, retired",
                "archived",
                ["Career"],
                "Kept for reference now that the 2026 syllabus has replaced it.",
                96,
            ),
        ]
        blog_count = 0
        for title, post_state, cat_names, excerpt, views in blog_post_specs:
            slug = slugify(title)
            if await blog_post_repo.get_by_slug(slug):
                continue
            post = BlogPost(
                title=title,
                slug=slug,
                content=f"# {title}\n\n{excerpt}\n\n" + ("Lorem ipsum body copy for the seeded post.\n\n" * 4),
                excerpt=excerpt,
                cover_image_url=f"https://cdn.mtnsacademy.dev/blog/{slug}.jpg",
                author_id=uid("moderator1"),
                category_ids=[blog_categories[c].id for c in cat_names if blog_categories[c].id],  # type: ignore[misc]
                category_names=cat_names,
                view_count=views,
                meta_title=title,
                meta_description=excerpt,
            )
            if post_state == "published":
                post.publish(NOW - timedelta(days=blog_count + 1))
            elif post_state == "scheduled":
                post.schedule(NOW + timedelta(days=7))
            elif post_state == "archived":
                post.archive()
            await blog_post_repo.create(post)
            blog_count += 1
        await session.commit()
        print(f"  blog: {len(blog_categories)} categories, {blog_count} posts")

        # ------------------------------------------------------------------
        # Counseling — slots in every status, bookings in every status.
        # A slot carries at most one pending-or-approved booking, so the
        # rejected and cancelled ones sit on slots that were released.
        # ------------------------------------------------------------------
        tomorrow = (NOW + timedelta(days=1)).replace(hour=4, minute=0, second=0, microsecond=0)

        async def make_slot(instructor_key: str, offset_hours: int, day_offset: int = 0) -> CounselingSlot | None:
            start = tomorrow + timedelta(days=day_offset, hours=offset_hours)
            # Match on the exact start time rather than list_overlapping, which
            # excludes cancelled slots by design and would therefore let the
            # cancelled seed slot be recreated on every run.
            taken, _ = await slot_repo.list_all(
                instructor_id=uid(instructor_key),
                start_from=start,
                start_to=start,
                pagination=PaginationParams(offset=0, limit=1),
            )
            if taken:
                return None
            return await slot_repo.create(
                CounselingSlot(instructor_id=uid(instructor_key), start_time=start, end_time=start + timedelta(hours=1))
            )

        slot_count = 0
        booking_count = 0

        open_slot = await make_slot("instructor1", 0)
        if open_slot:
            slot_count += 1

        held_slot = await make_slot("instructor1", 1)
        if held_slot:
            held_slot.hold()
            await slot_repo.update(held_slot)
            await booking_repo.create(
                CounselingBooking(slot_id=held_slot.id, student_id=uid("student1"))  # type: ignore[arg-type]
            )
            slot_count += 1
            booking_count += 1

        booked_slot = await make_slot("instructor1", 2)
        if booked_slot:
            booked_slot.hold()
            booked_slot.confirm()
            await slot_repo.update(booked_slot)
            approved = await booking_repo.create(
                CounselingBooking(slot_id=booked_slot.id, student_id=uid("student2"))  # type: ignore[arg-type]
            )
            approved.approve()
            await booking_repo.update(approved)
            slot_count += 1
            booking_count += 1

        cancelled_slot = await make_slot("instructor1", 3)
        if cancelled_slot:
            cancelled_slot.cancel()
            await slot_repo.update(cancelled_slot)
            slot_count += 1

        rejected_slot = await make_slot("instructor2", 0)
        if rejected_slot:
            rejected_booking = await booking_repo.create(
                CounselingBooking(slot_id=rejected_slot.id, student_id=uid("student4"))  # type: ignore[arg-type]
            )
            rejected_booking.reject()
            await booking_repo.update(rejected_booking)
            slot_count += 1
            booking_count += 1

        withdrawn_slot = await make_slot("instructor2", 1)
        if withdrawn_slot:
            withdrawn_booking = await booking_repo.create(
                CounselingBooking(slot_id=withdrawn_slot.id, student_id=uid("student3"))  # type: ignore[arg-type]
            )
            withdrawn_booking.cancel()
            await booking_repo.update(withdrawn_booking)
            slot_count += 1
            booking_count += 1

        for day in range(2, 5):
            extra = await make_slot("instructor2", 2, day_offset=day)
            if extra:
                slot_count += 1

        await session.commit()
        print(f"  counseling: {slot_count} slots, {booking_count} bookings")

        # ------------------------------------------------------------------
        # Notifications — every channel crossed with every status
        # ------------------------------------------------------------------
        notification_specs: list[tuple[str, NotificationChannel, str, str, str]] = [
            (
                "student1",
                NotificationChannel.IN_APP,
                "payment.succeeded",
                "Payment received",
                "We received your payment for HSC Physics Crash Course.",
            ),
            (
                "student1",
                NotificationChannel.IN_APP,
                "course.announcement",
                "New announcement",
                "An extra problem session has been added to your course.",
            ),
            (
                "student1",
                NotificationChannel.EMAIL,
                "enrollment.activated",
                "You are enrolled",
                "Your enrolment is active. Start learning any time.",
            ),
            (
                "student2",
                NotificationChannel.IN_APP,
                "counseling.approved",
                "Counseling approved",
                "Your counseling booking was approved.",
            ),
            (
                "student2",
                NotificationChannel.SMS,
                "payment.refunded",
                "Refund processed",
                "A partial refund of BDT 2000 has been processed.",
            ),
            (
                "student3",
                NotificationChannel.EMAIL,
                "payment.refunded",
                "Refund complete",
                "Your refund has been sent back to the original account.",
            ),
            (
                "student4",
                NotificationChannel.IN_APP,
                "payment.failed",
                "Payment failed",
                "Your card was declined. Try another method.",
            ),
            (
                "student4",
                NotificationChannel.SMS,
                "counseling.rejected",
                "Booking declined",
                "The instructor could not take that slot.",
            ),
            (
                "instructor1",
                NotificationChannel.IN_APP,
                "counseling.requested",
                "New booking request",
                "A student has applied for one of your slots.",
            ),
            (
                "admin1",
                NotificationChannel.EMAIL,
                "refund.requested",
                "Refund awaiting review",
                "A refund of BDT 500 is waiting for approval.",
            ),
        ]
        statuses = ["sent", "read", "sent", "read", "sent", "sent", "failed", "pending", "pending", "sent"]
        notification_count = 0
        for index, ((user_key, channel, ntype, title, body), delivery_state) in enumerate(
            zip(notification_specs, statuses, strict=True)
        ):
            # Key off the loop index, not the insert counter: a counter that only
            # advances on success shifts every later key when one row is skipped,
            # and re-running would then insert duplicates instead of colliding.
            notification = Notification(
                recipient_id=uid(user_key),
                channel=channel,
                type=ntype,
                title=title,
                body=body,
                payload={"seed": True, "type": ntype},
                dedupe_key=f"seed-{user_key}-{ntype}-{index}",
            )
            if delivery_state == "sent":
                notification.mark_sent()
            elif delivery_state == "read":
                notification.mark_sent()
                notification.mark_read()
            elif delivery_state == "failed":
                notification.mark_failed("SMTP connection refused.")
            created = await notification_repo.create(notification)
            if created:
                notification_count += 1
        await session.commit()
        print(f"  notifications: {notification_count}")

        # ------------------------------------------------------------------
        # Sessions — a live one, a revoked one, an expired one
        # ------------------------------------------------------------------
        session_count = 0
        if await session_repo.count_active_for_user(uid("student1")) == 0:
            live = await session_repo.create(
                UserSession(
                    user_id=uid("student1"),
                    refresh_jti=uuid4().hex,
                    expires_at=NOW + timedelta(days=7),
                    device_label="Chrome on Linux",
                    user_agent="Mozilla/5.0 (X11; Linux x86_64) Chrome/141.0",
                    ip_address="203.0.113.10",
                    last_active_at=NOW,
                )
            )
            session_count += 1

            second = await session_repo.create(
                UserSession(
                    user_id=uid("student1"),
                    refresh_jti=uuid4().hex,
                    expires_at=NOW + timedelta(days=7),
                    device_label="Safari on iPhone",
                    user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_2) Safari/605.1",
                    ip_address="203.0.113.44",
                    last_active_at=NOW - timedelta(hours=6),
                )
            )
            second.revoke(RevocationReason.USER_REVOKED)
            await session_repo.update(second)
            session_count += 1

            await session_repo.create(
                UserSession(
                    user_id=uid("student2"),
                    refresh_jti=uuid4().hex,
                    expires_at=NOW - timedelta(days=1),
                    device_label="Firefox on Windows",
                    user_agent="Mozilla/5.0 (Windows NT 10.0) Firefox/135.0",
                    ip_address="198.51.100.7",
                    last_active_at=NOW - timedelta(days=2),
                )
            )
            session_count += 1
            _ = live
        await session.commit()
        print(f"  sessions: {session_count}")

        # ------------------------------------------------------------------
        # OTPs — one valid, one already used, one expired. All hash the same
        # demo code so they can actually be submitted.
        # ------------------------------------------------------------------
        otp_count = 0
        otp_hash = get_password_hash(DEMO_OTP_CODE)
        student5_uuid = users["student5"].uuid or ""
        student1_uuid = users["student1"].uuid or ""

        if not await otp_repo.find_valid_by_user_and_type(student5_uuid, OtpType.EMAIL_VERIFY):
            await otp_repo.create(
                OneTimePassword(
                    user_uuid=student5_uuid,
                    otp_type=OtpType.EMAIL_VERIFY,
                    code_hash=otp_hash,
                    expires_at=NOW + timedelta(hours=1),
                )
            )
            otp_count += 1

            used = await otp_repo.create(
                OneTimePassword(
                    user_uuid=student1_uuid,
                    otp_type=OtpType.LOGIN,
                    code_hash=otp_hash,
                    expires_at=NOW + timedelta(minutes=5),
                )
            )
            used.mark_used()
            await otp_repo.mark_as_used(used.uuid or "")
            otp_count += 1

            await otp_repo.create(
                OneTimePassword(
                    user_uuid=student1_uuid,
                    otp_type=OtpType.PASSWORD_RESET,
                    code_hash=otp_hash,
                    expires_at=NOW - timedelta(minutes=10),
                )
            )
            otp_count += 1
        await session.commit()
        print(f"  otps: {otp_count}")


def _print_credentials() -> None:
    print("\nAccounts — every one uses the password below.")
    print(f"  password: {DEMO_PASSWORD}")
    print(f"  otp code: {DEMO_OTP_CODE}\n")
    width = max(len(u.email) for u in SEED_USERS)
    for spec in SEED_USERS:
        note = "" if spec.status is UserStatus.ACTIVE else f"  ({spec.status.value})"
        note = "  (soft deleted)" if spec.soft_deleted else note
        print(f"  {spec.email.ljust(width)}  {spec.role}{note}")
    print("\n  The superuser comes from FIRST_SUPERUSER_* in .env, seeded at startup.")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the development database.")
    parser.add_argument(
        "--reset", action="store_true", help="Clear seeded tables and non-superuser accounts before seeding."
    )
    args = parser.parse_args()

    print("Seeding development data...")
    await seed(reset=args.reset)
    _print_credentials()
    print("\nDone.")


if __name__ == "__main__":
    asyncio.run(main())
