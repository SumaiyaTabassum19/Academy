
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.auth.api.dependencies import get_rbac_repo

from app.modules.course.domain.interfaces import (
    ICourseAssignmentRepository,
    ICoursePriceRepository,
    ICourseRepository,
    IPublicCourseRepository,
)
from app.modules.course.infrastructure.persistence.assignment_repository import (
    SQLAlchemyCourseAssignmentRepository,
)
from app.modules.course.infrastructure.persistence.repository import (
    SQLAlchemyCoursePriceRepository,
    SQLAlchemyCourseRepository,
    SQLAlchemyPublicCourseRepository,
)

from app.modules.course.use_cases.create_course import CreateCourseUseCase
from app.modules.course.use_cases.delete_course import DeleteCourseUseCase
from app.modules.course.use_cases.get_course import GetCourseUseCase
from app.modules.course.use_cases.get_course_price import GetCoursePriceUseCase
from app.modules.course.use_cases.list_courses import ListCoursesUseCase
from app.modules.course.use_cases.public_catalog import (
    GetPublicCourseUseCase,
    ListPublicCoursesUseCase,
)
from app.modules.course.use_cases.set_course_price import SetCoursePriceUseCase
from app.modules.course.use_cases.update_course import UpdateCourseUseCase

from app.modules.course_category.domain.interfaces import (
    ICourseCategoryRepository,
)
from app.modules.course_category.infrastructure.persistence.repository import (
    SQLAlchemyCourseCategoryRepository,
)

from app.modules.course.use_cases.list_assignment_candidates import (
    ListCourseAssignmentCandidatesUseCase,
)
from app.modules.course.use_cases.get_course_assignments import (
    GetCourseAssignmentsUseCase,
)
from app.modules.course.use_cases.replace_course_assignments import (
    ReplaceCourseAssignmentsUseCase,
)

from app.modules.rbac.domain.interfaces import IRbacRepository


async def get_course_repo(
    db: AsyncSession = Depends(get_db),
) -> ICourseRepository:
    return SQLAlchemyCourseRepository(db)


async def get_course_assignment_repo(
    db: AsyncSession = Depends(get_db),
) -> ICourseAssignmentRepository:
    return SQLAlchemyCourseAssignmentRepository(db)


async def get_list_assignment_candidates_use_case(
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
) -> ListCourseAssignmentCandidatesUseCase:
    return ListCourseAssignmentCandidatesUseCase(
        assignment_repo=assignment_repo
    )


async def get_course_assignments_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
) -> GetCourseAssignmentsUseCase:
    return GetCourseAssignmentsUseCase(
        course_repo=course_repo,
        assignment_repo=assignment_repo,
    )


async def get_replace_course_assignments_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
) -> ReplaceCourseAssignmentsUseCase:
    return ReplaceCourseAssignmentsUseCase(
        course_repo=course_repo,
        assignment_repo=assignment_repo,
    )


async def get_category_repo(
    db: AsyncSession = Depends(get_db),
) -> ICourseCategoryRepository:
    return SQLAlchemyCourseCategoryRepository(db)


async def get_create_course_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    category_repo: ICourseCategoryRepository = Depends(get_category_repo),
) -> CreateCourseUseCase:
    return CreateCourseUseCase(
        course_repo=course_repo,
        category_repo=category_repo,
    )


async def get_update_course_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    category_repo: ICourseCategoryRepository = Depends(get_category_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
) -> UpdateCourseUseCase:
    return UpdateCourseUseCase(
        course_repo=course_repo,
        category_repo=category_repo,
        assignment_repo=assignment_repo,
        rbac_repo=rbac_repo,
    )


async def get_delete_course_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
) -> DeleteCourseUseCase:
    return DeleteCourseUseCase(
        course_repo=course_repo,
        assignment_repo=assignment_repo,
        rbac_repo=rbac_repo,
    )


async def get_course_query_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    category_repo: ICourseCategoryRepository = Depends(get_category_repo),
) -> GetCourseUseCase:
    return GetCourseUseCase(
        course_repo=course_repo,
        category_repo=category_repo,
    )


async def get_list_courses_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    category_repo: ICourseCategoryRepository = Depends(get_category_repo),
) -> ListCoursesUseCase:
    return ListCoursesUseCase(
        course_repo=course_repo,
        category_repo=category_repo,
    )


async def get_price_repo(
    db: AsyncSession = Depends(get_db),
) -> ICoursePriceRepository:
    return SQLAlchemyCoursePriceRepository(db)


async def get_set_course_price_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    price_repo: ICoursePriceRepository = Depends(get_price_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
) -> SetCoursePriceUseCase:
    return SetCoursePriceUseCase(
        course_repo=course_repo,
        price_repo=price_repo,
        assignment_repo=assignment_repo,
        rbac_repo=rbac_repo,
    )


async def get_get_course_price_use_case(
    course_repo: ICourseRepository = Depends(get_course_repo),
    price_repo: ICoursePriceRepository = Depends(get_price_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
) -> GetCoursePriceUseCase:
    return GetCoursePriceUseCase(
        course_repo=course_repo,
        price_repo=price_repo,
        assignment_repo=assignment_repo,
        rbac_repo=rbac_repo,
    )


async def get_public_course_repo(
    db: AsyncSession = Depends(get_db),
) -> IPublicCourseRepository:
    return SQLAlchemyPublicCourseRepository(db)


async def get_public_courses_use_case(
    repo: IPublicCourseRepository = Depends(get_public_course_repo),
    price_repo: ICoursePriceRepository = Depends(get_price_repo),
) -> ListPublicCoursesUseCase:
    return ListPublicCoursesUseCase(repo, price_repo)


async def get_public_course_use_case(
    repo: IPublicCourseRepository = Depends(get_public_course_repo),
    price_repo: ICoursePriceRepository = Depends(get_price_repo),
) -> GetPublicCourseUseCase:
    return GetPublicCourseUseCase(repo, price_repo)
