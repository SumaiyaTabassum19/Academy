from dataclasses import dataclass

from app.modules.user.domain.entities import User

JsonDict = dict[str, object]


@dataclass(frozen=True)
class CreateCourseCommand:
    name: str
    category_ids: list[int]
    description: str | None = None
    instructor: int | None = None
    created_by: int | None = None
    teaching_assistant: int | None = None
    content: JsonDict | None = None
    duration: int | None = None
    demo_video_url: str | None = None
    is_published: bool = False
    meta: JsonDict | None = None


@dataclass(frozen=True)
class UpdateCourseCommand:
    uuid: str
    actor: User | None = None
    name: str | None = None
    category_ids: list[int] | None = None
    description: str | None = None
    instructor: int | None = None
    created_by: int | None = None
    teaching_assistant: int | None = None
    content: JsonDict | None = None
    duration: int | None = None
    demo_video_url: str | None = None
    is_published: bool | None = None
    status: str | None = None
    meta: JsonDict | None = None


@dataclass(frozen=True)
class DeleteCourseCommand:
    uuid: str
    actor: User | None = None
