import Link from 'next/link';

import type { CourseSummary } from '@/lib/api';
import { formatDuration, formatPrice } from '@/lib/format';
import { Badge } from '@/components/ui';

export function CourseCard({ course }: { course: CourseSummary }) {
  const duration = formatDuration(course.duration);

  return (
    <article className="group relative flex flex-col rounded-[--radius-DEFAULT] border border-border bg-card p-5 transition-colors hover:border-primary/40">
      {course.course_details?.image_url && (
        <div className="-mx-5 -mt-5 mb-4 overflow-hidden rounded-t-[--radius-DEFAULT]">
          <img
            src={course.course_details.image_url}
            alt={`${course.name} course`}
            className="h-48 w-full object-cover transition-transform duration-500 group-hover:scale-105"
          />
        </div>
      )}

      <div className="flex flex-wrap gap-1.5">
        {course.categories.slice(0, 2).map(name => (
          <Badge key={name}>{name}</Badge>
        ))}
        {course.course_details?.level && (
          <Badge>{course.course_details.level}</Badge>
        )}
      </div>

      <h3 className="mt-3 text-lg font-semibold leading-snug">
        <Link
          href={`/courses/${course.slug}`}
          className="after:absolute after:inset-0 hover:underline"
        >
          {course.name}
        </Link>
      </h3>

      {course.description && (
        <p className="mt-2 line-clamp-3 text-sm text-muted-foreground">
          {course.description}
        </p>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        {course.average_rating != null && course.review_count > 0 ? (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-secondary px-3 py-1.5 text-xs font-semibold text-secondary-foreground">
            <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 fill-current text-primary"><path d="M12 2.5l2.9 5.88 6.49.94-4.7 4.58 1.11 6.47L12 17.31l-5.8 3.06 1.11-6.47-4.7-4.58 6.49-.94L12 2.5z" /></svg>
            <span>{course.average_rating.toFixed(1)}</span>
            <span className="font-medium">
              · {course.review_count} {course.review_count === 1 ? 'review' : 'reviews'}
            </span>
          </span>
        ) : (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-secondary px-3 py-1.5 text-xs font-semibold text-secondary-foreground">
            <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 fill-none stroke-current text-primary" strokeWidth="1.8"><path strokeLinecap="round" strokeLinejoin="round" d="M12 2.5l2.9 5.88 6.49.94-4.7 4.58 1.11 6.47L12 17.31l-5.8 3.06 1.11-6.47-4.7-4.58 6.49-.94L12 2.5z" /></svg>
            No reviews yet
          </span>
        )}

        <span className="inline-flex items-center gap-1.5 rounded-full border border-primary/20 bg-primary/5 px-3 py-1.5 text-xs font-semibold text-primary">
          <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 fill-none stroke-current" strokeWidth="1.8"><path strokeLinecap="round" strokeLinejoin="round" d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" /></svg>
          {(course.enrolled_count ?? 0).toLocaleString()} {(course.enrolled_count ?? 0) === 1 ? 'student enrolled' : 'students enrolled'}
        </span>
      </div>

      <div className="mt-auto flex items-baseline justify-between gap-3 pt-4">
        <span className="font-semibold tabular-nums">
          {course.price
            ? formatPrice(course.price.total_price, course.price.currency)
            : 'Free'}
        </span>

        {duration && (
          <span className="text-sm text-muted-foreground">{duration}</span>
        )}
      </div>
    </article>
  );
}
