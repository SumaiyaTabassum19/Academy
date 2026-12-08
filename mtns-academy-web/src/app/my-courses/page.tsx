'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

import type { CourseSummary } from '@/lib/api';
import {
  EnrolledCourseCard,
  type CourseProgressData,
  type EnrollmentCardData,
} from '@/components/enrolled-course-card';

type PortalItem = {
  enrollment: EnrollmentCardData;
  course: CourseSummary | null;
  module_count: number | null;
  progress: CourseProgressData | null;
};

export default function MyCoursesPage() {
  const [items, setItems] = useState<PortalItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [signedOut, setSignedOut] = useState(false);

  useEffect(() => {
    let active = true;

    fetch('/api/student/portal', { cache: 'no-store' })
      .then(async response => {
        const body = await response.json();

        if (response.status === 401) {
          if (active) setSignedOut(true);
          return;
        }

        if (!response.ok) {
          throw new Error(body.message ?? body.detail ?? 'Unable to load courses.');
        }

        if (active) {
          setItems(Array.isArray(body.items) ? body.items : []);
        }
      })
      .catch(cause => {
        if (active) {
          setError(cause instanceof Error ? cause.message : 'Unable to load courses.');
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const completedCourses = items.filter(
    item => item.progress && item.progress.percent >= 100,
  ).length;

  return (
    <main className="mx-auto min-h-[70vh] w-full max-w-7xl px-4 py-10 sm:px-6 lg:py-14">
      <section className="relative overflow-hidden rounded-3xl border border-border bg-card px-6 py-8 shadow-sm sm:px-9 sm:py-10">
        <div className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-primary/10 blur-3xl" />

        <div className="relative flex flex-wrap items-end justify-between gap-6">
          <div>
            <p className="text-sm font-bold tracking-[0.16em] text-primary">
              MTNS ACADEMY
            </p>
            <h1 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
              My Courses
            </h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-muted-foreground sm:text-base">
              Welcome to your learning space. Continue your courses and track your progress.
            </p>
          </div>

          <Link
            href="/courses"
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-border bg-background px-5 py-3 text-sm font-semibold transition-colors hover:border-primary hover:text-primary"
          >
            Explore Courses
            <span aria-hidden="true">→</span>
          </Link>
        </div>

        {!loading && !error && !signedOut && items.length > 0 && (
          <div className="relative mt-8 grid grid-cols-2 gap-3 border-t border-border pt-6 sm:max-w-md">
            <div>
              <p className="text-2xl font-bold tabular-nums">{items.length}</p>
              <p className="mt-1 text-xs text-muted-foreground">Enrolled courses</p>
            </div>
            <div>
              <p className="text-2xl font-bold tabular-nums">{completedCourses}</p>
              <p className="mt-1 text-xs text-muted-foreground">Completed courses</p>
            </div>
          </div>
        )}
      </section>

      {loading && (
        <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map(item => (
            <div
              key={item}
              className="h-[34rem] animate-pulse rounded-2xl border border-border bg-secondary/50"
            />
          ))}
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mt-8 rounded-xl border border-destructive/30 bg-destructive/10 p-5 text-sm"
        >
          {error}
        </div>
      )}

      {signedOut && (
        <div className="mt-8 rounded-2xl border border-border bg-card p-8 text-center">
          <div className="text-4xl">🔐</div>
          <h2 className="mt-4 text-xl font-semibold">Sign in to view your courses</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Your enrolled courses will appear here after you sign in.
          </p>
          <Link
            href="/courses"
            className="mt-5 inline-flex rounded-xl bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground"
          >
            Browse Courses
          </Link>
        </div>
      )}

      {!loading && !error && !signedOut && items.length === 0 && (
        <div className="mt-8 rounded-2xl border border-border bg-card px-6 py-16 text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-secondary text-3xl">
            📚
          </div>
          <h2 className="mt-5 text-xl font-semibold">No enrolled courses yet</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Explore our courses and start your learning journey.
          </p>
          <Link
            href="/courses"
            className="mt-5 inline-flex rounded-xl bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground"
          >
            Explore Courses
          </Link>
        </div>
      )}

      {!loading && !error && !signedOut && items.length > 0 && (
        <section className="mt-9">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-bold">Your learning library</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                All your enrolled courses in one place.
              </p>
            </div>
            <p className="text-sm font-medium text-muted-foreground">
              {items.length} {items.length === 1 ? 'course' : 'courses'}
            </p>
          </div>

          <div className="grid items-stretch gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {items.map(({ enrollment, course, module_count, progress }) => (
              course ? (
                <EnrolledCourseCard
                  key={enrollment.uuid}
                  enrollment={enrollment}
                  course={course}
                  moduleCount={module_count}
                  progress={progress}
                />
              ) : (
                <article
                  key={enrollment.uuid}
                  className="rounded-2xl border border-border bg-card p-6"
                >
                  <p className="text-xs font-semibold tracking-wide text-primary">
                    MY LEARNING
                  </p>
                  <h2 className="mt-3 font-semibold">Course details unavailable</h2>
                  <p className="mt-2 text-sm text-muted-foreground">
                    Please contact support if this course should be available.
                  </p>
                  <p className="mt-4 break-all text-xs text-muted-foreground">
                    Enrollment: {enrollment.uuid}
                  </p>
                </article>
              )
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
