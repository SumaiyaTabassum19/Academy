"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Hls from "hls.js";
import type { CourseDetail } from "@/lib/api";

type Lesson = NonNullable<CourseDetail["curriculum"][number]["lessons"]>[number];

type ProgressLesson = {
  lesson_key: string;
  status: string;
  completed_at: string | null;
};

type CourseProgress = {
  enrollment_uuid: string;
  total_lessons: number;
  completed_lessons: number;
  percent: number;
  lessons: ProgressLesson[];
};

type Props = {
  course: CourseDetail;
};

function unwrap<T>(body: unknown): T {
  if (body && typeof body === "object" && "data" in body) {
    return (body as { data: T }).data;
  }

  return body as T;
}

export function LearningPlayer({ course }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);

  const modules = useMemo(
    () =>
      [...(course.curriculum ?? [])]
        .sort((a, b) => a.order - b.order)
        .map(module => ({
          ...module,
          lessons: [...(module.lessons ?? [])].sort(
            (a, b) => a.order - b.order,
          ),
        })),
    [course.curriculum],
  );

  const lessons = useMemo(
    () => modules.flatMap(module => module.lessons),
    [modules],
  );

  const [activeLessonId, setActiveLessonId] = useState<string>(
    lessons[0]?.id ?? "",
  );

  const [progress, setProgress] = useState<CourseProgress | null>(null);
  const [loadingProgress, setLoadingProgress] = useState(true);
  const [playerError, setPlayerError] = useState("");
  const [actionError, setActionError] = useState("");
  const [completing, setCompleting] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const activeIndex = lessons.findIndex(
    lesson => lesson.id === activeLessonId,
  );

  const activeLesson = activeIndex >= 0 ? lessons[activeIndex] : null;

  const completedIds = useMemo(
    () =>
      new Set(
        (progress?.lessons ?? [])
          .filter(item => item.status === "completed")
          .map(item => item.lesson_key),
      ),
    [progress],
  );

  const isCompleted = activeLesson
    ? completedIds.has(activeLesson.id)
    : false;

  const loadProgress = useCallback(async () => {
    const response = await fetch(
      `/api/student/courses/${encodeURIComponent(course.uuid)}/progress`,
      { cache: "no-store" },
    );

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error("Please sign in to access your course.");
      }

      if (response.status === 403 || response.status === 404) {
        throw new Error("You do not have an active enrollment for this course.");
      }

      throw new Error("Unable to load course progress.");
    }

    const body = await response.json();
    const data = unwrap<CourseProgress>(body);

    setProgress(data);
  }, [course.uuid]);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const response = await fetch(
          `/api/student/courses/${encodeURIComponent(course.uuid)}/progress`,
          { cache: "no-store" },
        );

        if (!response.ok) {
          if (response.status === 401) {
            throw new Error("Please sign in to access your course.");
          }

          if (response.status === 403 || response.status === 404) {
            throw new Error("You do not have an active enrollment for this course.");
          }

          throw new Error("Unable to load course progress.");
        }

        const body = await response.json();
        const data = unwrap<CourseProgress>(body);

        if (!cancelled) setProgress(data);
      } catch (error) {
        if (!cancelled) {
          setActionError(
            error instanceof Error ? error.message : "Unable to load course progress.",
          );
        }
      } finally {
        if (!cancelled) setLoadingProgress(false);
      }
    }

    void load();

    return () => {
      cancelled = true;
    };
  }, [course.uuid]);

  useEffect(() => {
    const video = videoRef.current;

    if (!video || !activeLesson) return;

    setPlayerError("");
    video.pause();
    video.removeAttribute("src");
    video.load();

    const manifestUrl =
      `/api/course-media/courses/${encodeURIComponent(course.uuid)}` +
      `/lessons/${encodeURIComponent(activeLesson.id)}/media/manifest`;

    let hls: Hls | null = null;

    if (Hls.isSupported()) {
      hls = new Hls({
        enableWorker: true,
        lowLatencyMode: false,
      });

      hls.loadSource(manifestUrl);
      hls.attachMedia(video);

      hls.on(Hls.Events.ERROR, (_event, data) => {
        if (data.fatal) {
          setPlayerError(
            "Video could not be loaded. Please refresh or try again later.",
          );
          hls?.destroy();
          hls = null;
        }
      });
    } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
      video.src = manifestUrl;
    } else {
      setPlayerError("This browser does not support HLS video playback.");
    }

    return () => {
      hls?.destroy();
      video.pause();
      video.removeAttribute("src");
      video.load();
    };
  }, [course.uuid, activeLesson?.id]);

  const markComplete = async () => {
    if (!activeLesson || isCompleted || completing) return;

    setCompleting(true);
    setActionError("");

    try {
      const response = await fetch(
        `/api/student/courses/${encodeURIComponent(course.uuid)}` +
          `/lessons/${encodeURIComponent(activeLesson.id)}/complete`,
        {
          method: "POST",
          cache: "no-store",
        },
      );

      if (!response.ok) {
        throw new Error(
          response.status === 401
            ? "Please sign in again."
            : "Unable to update lesson progress.",
        );
      }

      await loadProgress();
    } catch (error) {
      setActionError(
        error instanceof Error ? error.message : "Unable to update progress.",
      );
    } finally {
      setCompleting(false);
    }
  };

  const selectLesson = (lesson: Lesson) => {
    setActiveLessonId(lesson.id);
    setActionError("");
  };

  if (lessons.length === 0) {
    return (
      <div className="rounded-2xl border border-border bg-card p-8 text-center">
        <h2 className="text-xl font-semibold">Course content is coming soon</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          The instructor has not added any lessons yet.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <header className="rounded-2xl border border-border bg-card p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
              MTNS Academy · Learning Portal
            </p>
            <h1 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">
              {course.name}
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              {progress
                ? `${progress.completed_lessons} of ${progress.total_lessons} lessons completed`
                : `${lessons.length} lessons`}
            </p>
          </div>

          <div className="min-w-28 text-right">
            <p className="text-2xl font-bold tabular-nums">
              {progress?.percent ?? 0}%
            </p>
            <p className="text-xs text-muted-foreground">Course progress</p>
          </div>
        </div>

        <div
          className="mt-5 h-2 overflow-hidden rounded-full bg-muted"
          role="progressbar"
          aria-label="Course progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress?.percent ?? 0}
        >
          <div
            className="h-full rounded-full bg-primary transition-all"
            style={{ width: `${progress?.percent ?? 0}%` }}
          />
        </div>
      </header>

      {actionError && (
        <div
          role="alert"
          className="rounded-xl border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive"
        >
          {actionError}
        </div>
      )}

      <div className="grid min-w-0 gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <main className="min-w-0 space-y-4">
          <section className="overflow-hidden rounded-2xl border border-border bg-black">
            <div className="relative aspect-video">
              <video
                ref={videoRef}
                className="absolute inset-0 h-full w-full"
                controls
                playsInline
                preload="none"
                controlsList="nodownload noplaybackrate"
                disablePictureInPicture
                onContextMenu={event => event.preventDefault()}
              />

              {playerError && (
                <div className="absolute inset-0 flex items-center justify-center bg-black/90 p-6 text-center text-sm text-white">
                  {playerError}
                </div>
              )}
            </div>
          </section>

          <section className="rounded-2xl border border-border bg-card p-5 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Current lesson
                </p>
                <h2 className="mt-1 text-xl font-semibold">
                  {activeLesson?.title}
                </h2>
              </div>

              {isCompleted && (
                <span className="rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
                  Completed
                </span>
              )}
            </div>

            <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
              <button
                type="button"
                disabled={activeIndex <= 0}
                onClick={() => setActiveLessonId(lessons[activeIndex - 1].id)}
                className="rounded-lg border border-border px-4 py-2.5 text-sm font-medium transition hover:bg-muted disabled:cursor-not-allowed disabled:opacity-40"
              >
                ← Previous
              </button>

              <button
                type="button"
                onClick={markComplete}
                disabled={isCompleted || completing || loadingProgress}
                className="rounded-lg bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {completing
                  ? "Saving..."
                  : isCompleted
                    ? "✓ Completed"
                    : "Mark as Complete"}
              </button>

              <button
                type="button"
                disabled={activeIndex < 0 || activeIndex >= lessons.length - 1}
                onClick={() => setActiveLessonId(lessons[activeIndex + 1].id)}
                className="rounded-lg border border-border px-4 py-2.5 text-sm font-medium transition hover:bg-muted disabled:cursor-not-allowed disabled:opacity-40"
              >
                Next →
              </button>
            </div>
          </section>
        </main>

        <aside className="min-w-0 overflow-hidden rounded-2xl border border-border bg-card">
          <button
            type="button"
            onClick={() => setSidebarOpen(value => !value)}
            className="flex w-full items-center justify-between border-b border-border px-5 py-4 text-left"
            aria-expanded={sidebarOpen}
          >
            <span>
              <span className="block font-semibold">Course content</span>
              <span className="mt-1 block text-xs text-muted-foreground">
                {completedIds.size} / {lessons.length} lessons completed
              </span>
            </span>
            <span aria-hidden="true">{sidebarOpen ? "−" : "+"}</span>
          </button>

          {sidebarOpen && (
            <div className="max-h-[70vh] space-y-4 overflow-y-auto p-3">
              {modules.map((module, moduleIndex) => (
                <section key={module.id}>
                  <div className="px-3 py-2">
                    <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      Module {moduleIndex + 1}
                    </p>
                    <h3 className="mt-1 text-sm font-semibold">{module.title}</h3>
                  </div>

                  <div className="space-y-1">
                    {module.lessons.map((lesson, lessonIndex) => {
                      const selected = lesson.id === activeLessonId;
                      const completed = completedIds.has(lesson.id);

                      return (
                        <button
                          key={lesson.id}
                          type="button"
                          onClick={() => selectLesson(lesson)}
                          className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left transition ${
                            selected
                              ? "bg-primary/10 text-primary"
                              : "hover:bg-muted"
                          }`}
                        >
                          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-border text-xs">
                            {completed ? "✓" : lessonIndex + 1}
                          </span>

                          <span className="min-w-0 flex-1">
                            <span className="block text-sm font-medium">
                              {lesson.title}
                            </span>
                            <span className="mt-0.5 block text-xs text-muted-foreground">
                              {completed ? "Completed" : "Lesson"}
                            </span>
                          </span>

                          {selected && (
                            <span className="text-xs font-semibold">NOW</span>
                          )}
                        </button>
                      );
                    })}
                  </div>
                </section>
              ))}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}