"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type PortalCourse = {
  enrollment: Record<string, unknown>;
  course: Record<string, unknown> | null;
  module_count: number | null;
  progress: {
    total_lessons: number;
    completed_lessons: number;
    percent: number;
  } | null;
};

type DashboardData = {
  name: string;
  courses: PortalCourse[];
};

function getName(value: unknown): string {
  if (!value || typeof value !== "object") return "Student";

  const outer = value as Record<string, unknown>;
  const data =
    outer.data && typeof outer.data === "object"
      ? (outer.data as Record<string, unknown>)
      : outer;

  const first = typeof data.first_name === "string" ? data.first_name : "";
  const last = typeof data.last_name === "string" ? data.last_name : "";
  const full = `${first} ${last}`.trim();

  if (full) return full;
  if (typeof data.name === "string" && data.name) return data.name;
  if (typeof data.username === "string" && data.username) return data.username;

  return "Student";
}

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState<DashboardData>({
    name: "Student",
    courses: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      try {
        const [profileResponse, portalResponse] = await Promise.all([
          fetch("/api/auth/profile", {
            credentials: "include",
            cache: "no-store",
          }),
          fetch("/api/student/portal", {
            credentials: "include",
            cache: "no-store",
          }),
        ]);

        if (profileResponse.status === 401 || portalResponse.status === 401) {
          window.location.assign("/login?redirect=%2Fdashboard");
          return;
        }

        if (!profileResponse.ok || !portalResponse.ok) {
          throw new Error("Unable to load your student dashboard. Please try again.");
        }

        const [profile, portal] = await Promise.all([
          profileResponse.json(),
          portalResponse.json(),
        ]);

        const items = Array.isArray(portal.items)
          ? (portal.items as PortalCourse[])
          : Array.isArray(portal.data?.items)
            ? (portal.data.items as PortalCourse[])
            : [];

        if (active) {
          setDashboard({
            name: getName(profile),
            courses: items,
          });
          setError("");
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load your student dashboard.",
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadDashboard();

    return () => {
      active = false;
    };
  }, []);

  const totalCourses = dashboard.courses.length;
  const completedCourses = dashboard.courses.filter(
    (item) => (item.progress?.percent ?? 0) >= 100,
  ).length;
  const inProgressCourses = dashboard.courses.filter(
    (item) =>
      (item.progress?.percent ?? 0) > 0 &&
      (item.progress?.percent ?? 0) < 100,
  ).length;

  return (
    <div className="space-y-6">
      <section className="overflow-hidden rounded-2xl bg-gradient-to-br from-[#7F3038] to-[#A14646] p-6 text-white shadow-sm sm:p-8">
        <p className="text-sm font-medium text-white/75">
          YOUR LEARNING JOURNEY
        </p>
        <h1 className="mt-2 text-2xl font-bold sm:text-3xl">
          Welcome back, {dashboard.name}!
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-white/80">
          Continue learning, follow your course progress and manage your
          MTNS Academy activities from one place.
        </p>
        <Link
          href="/courses"
          className="mt-5 inline-flex rounded-xl bg-white px-5 py-2.5 text-sm font-semibold text-[#873941] transition hover:bg-white/90"
        >
          Explore Courses
        </Link>
      </section>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300"
        >
          {error}
        </div>
      )}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {[
          {
            label: "Enrolled Courses",
            value: loading ? "—" : totalCourses,
            icon: "▤",
          },
          {
            label: "In Progress",
            value: loading ? "—" : inProgressCourses,
            icon: "◷",
          },
          {
            label: "Completed Courses",
            value: loading ? "—" : completedCourses,
            icon: "✓",
          },
        ].map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-border bg-card p-5"
          >
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">{stat.label}</p>
              <span className="text-xl text-primary" aria-hidden="true">
                {stat.icon}
              </span>
            </div>
            <p className="mt-3 text-3xl font-bold tabular-nums text-foreground">
              {stat.value}
            </p>
          </div>
        ))}
      </section>

      <section className="rounded-2xl border border-border bg-card p-5 sm:p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              Continue Learning
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Your enrolled courses and learning progress
            </p>
          </div>
          <Link
            href="/my-courses"
            className="text-sm font-semibold text-primary hover:underline"
          >
            View all courses →
          </Link>
        </div>

        {loading ? (
          <p className="py-8 text-center text-sm text-muted-foreground">
            Loading your courses...
          </p>
        ) : dashboard.courses.length === 0 ? (
          <div className="rounded-xl border border-dashed border-border px-5 py-10 text-center">
            <p className="font-semibold text-foreground">
              No enrolled courses yet
            </p>
            <p className="mt-2 text-sm text-muted-foreground">
              Explore our courses and start your learning journey.
            </p>
            <Link
              href="/courses"
              className="mt-4 inline-flex rounded-xl bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground hover:opacity-90"
            >
              Browse Courses
            </Link>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {dashboard.courses.slice(0, 4).map((item, index) => {
              const course = item.course;
              const slug =
                typeof course?.slug === "string" ? course.slug : "";
              const title =
                (typeof course?.title === "string" && course.title) ||
                (typeof course?.name === "string" && course.name) ||
                slug ||
                "Enrolled Course";
              const percent = Math.round(item.progress?.percent ?? 0);

              return (
                <article
                  key={
                    slug ||
                    String(item.enrollment.id ?? item.enrollment.uuid ?? index)
                  }
                  className="rounded-xl border border-border p-4"
                >
                  <h3 className="font-semibold text-foreground">{title}</h3>
                  <div className="mt-4 flex items-center justify-between text-xs text-muted-foreground">
                    <span>Learning progress</span>
                    <span className="font-semibold tabular-nums text-foreground">
                      {percent}%
                    </span>
                  </div>
                  <div
                    className="mt-2 h-2 overflow-hidden rounded-full bg-muted"
                    role="progressbar"
                    aria-valuenow={percent}
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-label={`${title} progress`}
                  >
                    <div
                      className="h-full rounded-full bg-primary transition-all"
                      style={{ width: `${percent}%` }}
                    />
                  </div>
                  <div className="mt-4 flex items-center justify-between gap-3">
                    <span className="text-xs text-muted-foreground">
                      {item.progress
                        ? `${item.progress.completed_lessons}/${item.progress.total_lessons} lessons`
                        : "Progress not available"}
                    </span>
                    {slug ? (
                      <Link
                        href={`/ncourse/${encodeURIComponent(slug)}`}
                        className="text-sm font-semibold text-primary hover:underline"
                      >
                        Continue →
                      </Link>
                    ) : (
                      <Link
                        href="/my-courses"
                        className="text-sm font-semibold text-primary hover:underline"
                      >
                        View course →
                      </Link>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}