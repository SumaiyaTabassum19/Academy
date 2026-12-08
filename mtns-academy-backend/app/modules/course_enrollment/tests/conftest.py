from datetime import UTC, datetime

import pytest
import uuid_utils

from app.core.pagination import PaginationParams
from app.modules.course.domain.entities import CoursePrice
from app.modules.course.domain.interfaces import ICoursePriceRepository
from app.modules.course.tests.conftest import InMemoryCourseRepository
from app.modules.course_enrollment.domain.entities import CourseEnrollment, EnrollmentStatus, PaymentStatus
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository
from app.modules.user.tests.conftest import InMemoryUserRepository


class InMemoryCourseEnrollmentRepository(ICourseEnrollmentRepository):
    def __init__(self) -> None:
        self._store: dict[int, CourseEnrollment] = {}
        self._next_id = 1

    def _find_by(self, predicate) -> CourseEnrollment | None:
        for enrollment in self._store.values():
            if predicate(enrollment):
                return enrollment
        return None

    async def get_by_id(self, enrollment_id: int) -> CourseEnrollment | None:
        return self._store.get(enrollment_id)

    async def get_by_uuid(self, uuid: str) -> CourseEnrollment | None:
        return self._find_by(lambda e: e.uuid == uuid)

    async def get_by_course_and_student(self, course_id: int, student_id: int) -> CourseEnrollment | None:
        return self._find_by(lambda e: e.course_id == course_id and e.student_id == student_id)

    async def create(self, enrollment: CourseEnrollment) -> CourseEnrollment:
        enrollment.id = self._next_id
        self._next_id += 1
        enrollment.uuid = str(uuid_utils.uuid7())
        self._store[enrollment.id] = enrollment
        return enrollment

    async def update(self, enrollment: CourseEnrollment) -> CourseEnrollment:
        assert enrollment.id is not None
        self._store[enrollment.id] = enrollment
        return enrollment

    async def list_all(
        self,
        course_id: int | None = None,
        student_id: int | None = None,
        enrollment_status: EnrollmentStatus | None = None,
        payment_status: PaymentStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CourseEnrollment], int]:
        items = list(self._store.values())
        if course_id is not None:
            items = [e for e in items if e.course_id == course_id]
        if student_id is not None:
            items = [e for e in items if e.student_id == student_id]
        if enrollment_status is not None:
            items = [e for e in items if e.enrollment_status == enrollment_status]
        if payment_status is not None:
            items = [e for e in items if e.payment_status == payment_status]
        total = len(items)
        return items[pagination.offset : pagination.offset + pagination.limit], total


@pytest.fixture
def enrollment_repo() -> InMemoryCourseEnrollmentRepository:
    return InMemoryCourseEnrollmentRepository()


@pytest.fixture
def course_repo() -> InMemoryCourseRepository:
    return InMemoryCourseRepository()


@pytest.fixture
def user_repo() -> InMemoryUserRepository:
    return InMemoryUserRepository()


class InMemoryCoursePriceRepository(ICoursePriceRepository):
    def __init__(self) -> None:
        self.store: dict[int, CoursePrice] = {}
        self._next_id = 1

    async def get_active_for_course(self, course_id: int) -> CoursePrice | None:
        for price in self.store.values():
            if price.course_id == course_id and price.is_active:
                return price
        return None

    async def get_by_id(self, price_id: int) -> CoursePrice | None:
        return self.store.get(price_id)

    async def list_for_course(self, course_id: int) -> list[CoursePrice]:
        return [p for p in self.store.values() if p.course_id == course_id]

    async def supersede(self, course_id: int, price: CoursePrice) -> CoursePrice:
        for existing in self.store.values():
            if existing.course_id == course_id and existing.is_active:
                existing.deactivate()
        price.id = self._next_id
        self._next_id += 1
        price.uuid = str(uuid_utils.uuid7())
        price.effective_from = datetime.now(UTC)
        self.store[price.id] = price
        return price


@pytest.fixture
def price_repo() -> InMemoryCoursePriceRepository:
    return InMemoryCoursePriceRepository()
