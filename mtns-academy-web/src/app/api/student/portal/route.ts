import { cookies } from 'next/headers';
import { NextResponse } from 'next/server';

import { API_BASE_URL } from '@/lib/config';

const ACCESS_COOKIE = 'mtns_access_token';

type CourseProgress = {
  total_lessons: number;
  completed_lessons: number;
  percent: number;
};

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function unwrap(value: unknown): unknown {
  if (!value || typeof value !== 'object') return value;

  const record = value as Record<string, unknown>;
  return record.data ?? value;
}

function getItems(value: unknown): unknown[] {
  const unwrapped = unwrap(value);

  if (Array.isArray(unwrapped)) return unwrapped;

  if (unwrapped && typeof unwrapped === 'object') {
    const record = unwrapped as Record<string, unknown>;
    if (Array.isArray(record.items)) return record.items;
  }

  return [];
}

function getRecord(value: unknown): Record<string, unknown> | null {
  const unwrapped = unwrap(value);

  if (!unwrapped || typeof unwrapped !== 'object' || Array.isArray(unwrapped)) {
    return null;
  }

  return unwrapped as Record<string, unknown>;
}

async function fetchCourseLearningData(
  course: Record<string, unknown>,
  headers: Record<string, string>,
): Promise<{
  course: Record<string, unknown>;
  module_count: number | null;
  progress: CourseProgress | null;
}> {
  const uuid = typeof course.uuid === 'string' ? course.uuid : '';
  const slug = typeof course.slug === 'string' ? course.slug : '';

  const [detailResult, progressResult] = await Promise.allSettled([
    slug
      ? fetch(`${API_BASE_URL}/public/courses/${encodeURIComponent(slug)}`, {
          headers: { Accept: 'application/json' },
          cache: 'no-store',
        })
      : Promise.reject(new Error('Course slug is unavailable.')),

    uuid
      ? fetch(`${API_BASE_URL}/enrollments/courses/${encodeURIComponent(uuid)}/progress`, {
          headers,
          cache: 'no-store',
        })
      : Promise.reject(new Error('Course UUID is unavailable.')),
  ]);

  let enrichedCourse = course;
  let moduleCount: number | null = null;
  let progress: CourseProgress | null = null;

  if (detailResult.status === 'fulfilled' && detailResult.value.ok) {
    const detailBody = await readJson(detailResult.value);
    const detail = getRecord(detailBody);

    if (detail) {
      enrichedCourse = { ...course, ...detail };

      if (Array.isArray(detail.curriculum)) {
        moduleCount = detail.curriculum.length;
      }
    }
  }

  if (progressResult.status === 'fulfilled' && progressResult.value.ok) {
    const progressBody = await readJson(progressResult.value);
    const data = getRecord(progressBody);

    if (
      data &&
      typeof data.total_lessons === 'number' &&
      typeof data.completed_lessons === 'number' &&
      typeof data.percent === 'number'
    ) {
      progress = {
        total_lessons: data.total_lessons,
        completed_lessons: data.completed_lessons,
        percent: Math.max(0, Math.min(100, data.percent)),
      };
    }
  }

  return {
    course: enrichedCourse,
    module_count: moduleCount,
    progress,
  };
}

export async function GET() {
  const cookieStore = await cookies();
  const accessToken = cookieStore.get(ACCESS_COOKIE)?.value;

  if (!accessToken) {
    return NextResponse.json(
      { message: 'Please sign in to view your courses.' },
      { status: 401 },
    );
  }

  try {
    const headers = {
      Accept: 'application/json',
      Authorization: `Bearer ${accessToken}`,
    };

    const [enrollmentResponse, courseResponse] = await Promise.all([
      fetch(`${API_BASE_URL}/enrollments/self?limit=100&offset=0`, {
        headers,
        cache: 'no-store',
      }),
      fetch(`${API_BASE_URL}/public/courses?limit=100&offset=0`, {
        headers: { Accept: 'application/json' },
        cache: 'no-store',
      }),
    ]);

    const [enrollmentBody, courseBody] = await Promise.all([
      readJson(enrollmentResponse),
      readJson(courseResponse),
    ]);

    if (!enrollmentResponse.ok) {
      return NextResponse.json(
        enrollmentBody ?? { message: 'Unable to load your enrollments.' },
        { status: enrollmentResponse.status },
      );
    }

    if (!courseResponse.ok) {
      return NextResponse.json(
        courseBody ?? { message: 'Unable to load the course catalogue.' },
        { status: courseResponse.status },
      );
    }

    const enrollments = getItems(enrollmentBody) as Array<Record<string, unknown>>;
    const courses = getItems(courseBody) as Array<Record<string, unknown>>;

    const courseById = new Map<number, Record<string, unknown>>(
      courses
        .filter(course => typeof course.id === 'number')
        .map(course => [course.id as number, course]),
    );

    const matched = enrollments.map(enrollment => ({
      enrollment,
      course: courseById.get(Number(enrollment.course_id)) ?? null,
    }));

    const uniqueCourses = new Map<string, Promise<{
      course: Record<string, unknown>;
      module_count: number | null;
      progress: CourseProgress | null;
    }>>();

    for (const item of matched) {
      if (!item.course) continue;

      const uuid = String(item.course.uuid ?? '');
      if (!uuid || uniqueCourses.has(uuid)) continue;

      uniqueCourses.set(
        uuid,
        fetchCourseLearningData(item.course, headers),
      );
    }

    const learningData = new Map(
      await Promise.all(
        Array.from(uniqueCourses.entries()).map(async ([uuid, promise]) => [
          uuid,
          await promise,
        ] as const),
      ),
    );

    const items = matched.map(({ enrollment, course }) => {
      if (!course) {
        return {
          enrollment,
          course: null,
          module_count: null,
          progress: null,
        };
      }

      const data = learningData.get(String(course.uuid ?? ''));

      return {
        enrollment,
        course: data?.course ?? course,
        module_count: data?.module_count ?? null,
        progress: data?.progress ?? null,
      };
    });

    return NextResponse.json({ items });
  } catch (error) {
    console.error('Student portal API error:', error);

    return NextResponse.json(
      { message: 'Unable to load student portal data.' },
      { status: 503 },
    );
  }
}
