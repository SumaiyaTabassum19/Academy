import Link from 'next/link';

import type { CourseSummary } from '@/lib/api';
import { formatDuration } from '@/lib/format';

export type EnrollmentCardData = {
  uuid: string;
  enrollment_status: string;
  payment_status: string;
  payment_type: string;
  total_amount?: string | number | null;
  currency?: string | null;
};

export type CourseProgressData = {
  total_lessons: number;
  completed_lessons: number;
  percent: number;
};

function pretty(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, letter => letter.toUpperCase());
}

export function EnrolledCourseCard({
  course,
  enrollment,
  moduleCount,
  progress,
}: {
  course: CourseSummary;
  enrollment: EnrollmentCardData;
  moduleCount: number | null;
  progress: CourseProgressData | null;
}) {
  const duration = formatDuration(course.duration);
  const imageUrl = course.course_details?.image_url;
  const categories = Array.isArray(course.categories) ? course.categories : [];

  return (
    <article className="group flex min-w-0 flex-col overflow-hidden rounded-2xl border border-border bg-card shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-primary/40 hover:shadow-xl">
      <Link
        href={`/ncourse/${course.slug}`}
        aria-label={`Continue learning ${course.name}`}
        className="relative block overflow-hidden bg-secondary"
      >
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={`${course.name} course`}
            className="h-52 w-full object-cover transition-transform duration-500 group-hover:scale-105"
          />
        ) : (
          <div className="flex h-52 items-center justify-center bg-gradient-to-br from-primary/10 to-secondary">
            <span className="text-6xl font-bold text-primary/40">
              {course.name.slice(0, 1).toUpperCase()}
            </span>
          </div>
        )}

        <span className="absolute left-4 top-4 rounded-full border border-white/20 bg-black/65 px-3 py-1.5 text-xs font-semibold tracking-wide text-white backdrop-blur">
          MY LEARNING
        </span>
      </Link>

      <div className="flex flex-1 flex-col p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-2">
          {categories.slice(0, 2).map(category => (
            <span
              key={category}
              className="rounded-full bg-secondary px-3 py-1 text-xs font-medium text-secondary-foreground"
            >
              {category}
            </span>
          ))}
          {course.course_details?.level && (
            <span className="rounded-full border border-border px-3 py-1 text-xs font-medium text-muted-foreground">
              {course.course_details.level}
            </span>
          )}
        </div>

        <h2 className="mt-4 line-clamp-2 min-h-[3.5rem] text-lg font-bold leading-snug">
          {course.name}
        </h2>

        {course.description && (
          <p className="mt-2 line-clamp-2 min-h-10 text-sm leading-relaxed text-muted-foreground">
            {course.description}
          </p>
        )}

        <div className="mt-5 grid grid-cols-2 gap-3">
          <div className="rounded-xl bg-secondary/70 px-3 py-3">
            <p className="text-xs text-muted-foreground">Modules</p>
            <p className="mt-1 text-lg font-bold tabular-nums">
              {moduleCount === null ? '—' : moduleCount}
            </p>
          </div>
          <div className="rounded-xl bg-secondary/70 px-3 py-3">
            <p className="text-xs text-muted-foreground">Total classes</p>
            <p className="mt-1 text-lg font-bold tabular-nums">
              {progress === null ? '—' : progress.total_lessons}
            </p>
          </div>
        </div>

        <div className="mt-5">
          <div className="flex items-center justify-between gap-3">
            <span className="text-sm font-semibold">Your progress</span>
            {progress ? (
              <span className="text-sm font-bold tabular-nums text-primary">
                {progress.percent}%
              </span>
            ) : (
              <span className="text-xs text-muted-foreground">
                Unavailable
              </span>
            )}
          </div>

          <div
            className="mt-2 h-2.5 overflow-hidden rounded-full bg-secondary"
            role="progressbar"
            aria-label={`${course.name} completion progress`}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress?.percent ?? 0}
          >
            {progress && (
              <div
                className="h-full rounded-full bg-primary transition-all duration-500"
                style={{ width: `${progress.percent}%` }}
              />
            )}
          </div>

          <p className="mt-2 text-xs text-muted-foreground">
            {progress
              ? `${progress.completed_lessons} of ${progress.total_lessons} classes completed`
              : 'Progress information is not available right now.'}
          </p>
        </div>

        <div className="mt-5 flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-primary/20 bg-primary/5 px-3 py-1 text-xs font-semibold text-primary">
            {pretty(enrollment.enrollment_status)}
          </span>
          <span className="rounded-full border border-border px-3 py-1 text-xs text-muted-foreground">
            Payment: {pretty(enrollment.payment_status)}
          </span>
        </div>

        <div className="mt-auto border-t border-border pt-5 mt-6">
          <div className="mb-4 flex items-center justify-between gap-3 text-xs text-muted-foreground">
            <span>{duration || 'Enrolled course'}</span>
            <span>{pretty(enrollment.payment_type)}</span>
          </div>

          <Link
            href={`/ncourse/${course.slug}`}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90"
          >
            Continue Learning
            <span aria-hidden="true">→</span>
          </Link>
        </div>
      </div>
    </article>
  );
}
