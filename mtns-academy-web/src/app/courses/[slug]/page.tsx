import type { Metadata } from 'next';
import { notFound } from 'next/navigation';

import { JsonLd } from '@/components/jsonld';
import { CourseDetailsTabs } from '@/components/course-details-tabs';
import { Badge, Breadcrumbs, Button, Container } from '@/components/ui';
import { getCourse, getCourseReviews, listCourses, MAX_PAGE_SIZE } from '@/lib/api';
import { formatDuration, formatPrice } from '@/lib/format';
import { breadcrumbSchema, courseSchema } from '@/lib/schema';

export const revalidate = 600;

export async function generateStaticParams() {
  const courses = await listCourses({ limit: MAX_PAGE_SIZE });
  return courses.items.map(course => ({ slug: course.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const course = await getCourse(slug);

  if (!course) {
    return {
      title: 'Course not found',
      robots: { index: false, follow: false },
    };
  }

  return {
    title: course.name,
    description: course.description ?? `${course.name} at MTNS Academy.`,
    alternates: { canonical: `/courses/${course.slug}` },
    openGraph: {
      type: 'article',
      title: course.name,
      description: course.description ?? undefined,
      url: `/courses/${course.slug}`,
    },
  };
}

/**
 * Converts supported YouTube URLs (including Shorts) into an embed URL.
 * Returns null for non-YouTube URLs.
 */
function getYouTubeEmbedUrl(source: string): string | null {
  try {
    const url = new URL(source);
    const host = url.hostname.replace(/^www\./, '').toLowerCase();

    let videoId: string | null = null;

    if (host === 'youtu.be') {
      videoId = url.pathname.split('/').filter(Boolean)[0] ?? null;
    } else if (
      host === 'youtube.com' ||
      host === 'm.youtube.com' ||
      host === 'youtube-nocookie.com'
    ) {
      const parts = url.pathname.split('/').filter(Boolean);

      if (url.pathname === '/watch') {
        videoId = url.searchParams.get('v');
      } else if (
        ['shorts', 'embed', 'live'].includes(parts[0] ?? '')
      ) {
        videoId = parts[1] ?? null;
      }
    }

    if (!videoId || !/^[a-zA-Z0-9_-]{11}$/.test(videoId)) {
      return null;
    }

    return `https://www.youtube-nocookie.com/embed/${videoId}`;
  } catch {
    return null;
  }
}

export default async function CoursePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const course = await getCourse(slug);

  if (!course) notFound();

  const publicReviews = await getCourseReviews(course.uuid);

  const trail = [
    { name: 'Home', path: '/' },
    { name: 'Courses', path: '/courses' },
    { name: course.name, path: `/courses/${course.slug}` },
  ];

  const duration = formatDuration(course.duration);
  const youtubeEmbedUrl = course.demo_video_url
    ? getYouTubeEmbedUrl(course.demo_video_url)
    : null;

  return (
    <Container className="py-12">
      <Breadcrumbs trail={trail} />

      <div className="mt-6 grid gap-10 lg:grid-cols-[1fr_20rem]">
        <div>
          <div className="flex flex-wrap gap-1.5">
            {course.categories.map(name => (
              <Badge key={name}>{name}</Badge>
            ))}
          </div>

          <h1 className="mt-4 text-3xl font-semibold tracking-tight sm:text-4xl">
            {course.name}
          </h1>


          {course.course_details && (
            <section className="mt-8 rounded-[--radius-DEFAULT] border border-border bg-card p-5">
              <h2 className="text-xl font-semibold">Course Information</h2>

              <dl className="mt-4 grid gap-4 sm:grid-cols-3">
                {course.course_details.level && (
                  <div>
                    <dt className="text-sm text-muted-foreground">Course Level</dt>
                    <dd className="mt-1 font-medium">{course.course_details.level}</dd>
                  </div>
                )}

                {course.course_details.start_date && (
                  <div>
                    <dt className="text-sm text-muted-foreground">Start Date</dt>
                    <dd className="mt-1 font-medium">{course.course_details.start_date}</dd>
                  </div>
                )}

                {course.course_details.certificate !== null &&
                  course.course_details.certificate !== undefined && (
                    <div>
                      <dt className="text-sm text-muted-foreground">Certificate</dt>
                      <dd className="mt-1 font-medium">
                        {course.course_details.certificate ? 'Certificate included' : 'No certificate'}
                      </dd>
                    </div>
                  )}
              </dl>
            </section>
          )}

          {(course.course_details?.learning_outcomes?.length ?? 0) > 0 && (
            <section className="mt-8">
              <h2 className="text-xl font-semibold">What You Will Learn</h2>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
                {course.course_details?.learning_outcomes?.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </section>
          )}

          {(course.course_details?.audience?.length ?? 0) > 0 && (
            <section className="mt-8">
              <h2 className="text-xl font-semibold">Who Should Attend</h2>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
                {course.course_details?.audience?.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </section>
          )}

          {(course.course_details?.materials_included?.length ?? 0) > 0 && (
            <section className="mt-8">
              <h2 className="text-xl font-semibold">Materials Included</h2>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
                {course.course_details?.materials_included?.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </section>
          )}

          {(course.course_details?.features?.length ?? 0) > 0 && (
            <section className="mt-8">
              <h2 className="text-xl font-semibold">Course Features</h2>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
                {course.course_details?.features?.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </section>
          )}

          {course.demo_video_url && (
            <section className="mt-8">
              <h2 className="text-xl font-semibold">Preview</h2>

              {youtubeEmbedUrl ? (
                <div className="mt-3 aspect-video overflow-hidden rounded-[--radius-DEFAULT] border border-border bg-sidebar">
                  <iframe
                    className="h-full w-full"
                    src={youtubeEmbedUrl}
                    title={`${course.name} video preview`}
                    loading="lazy"
                    referrerPolicy="strict-origin-when-cross-origin"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                    allowFullScreen
                  />
                </div>
              ) : (
                <video
                  className="mt-3 w-full rounded-[--radius-DEFAULT] border border-border"
                  controls
                  preload="metadata"
                  src={course.demo_video_url}
                >
                  Your browser does not support video playback.
                </video>
              )}
            </section>
          )}

          <CourseDetailsTabs
            courseUuid={course.uuid}
            courseName={course.name}
            courseDescription={course.description}
            curriculum={course.curriculum}
            lessonCount={course.lesson_count}
            initialReviews={publicReviews ?? []}
            initialAverageRating={course.average_rating ?? null}
            initialReviewCount={course.review_count ?? 0}
          />
        </div>

        <aside className="lg:sticky lg:top-24 lg:self-start">
          <div className="rounded-[--radius-DEFAULT] border border-border bg-card p-6">
            <p className="text-3xl font-semibold tabular-nums">
              {course.price
                ? formatPrice(
                    course.price.total_price,
                    course.price.currency,
                  )
                : 'Free'}
            </p>

            {course.price?.discount_price &&
              course.price.discount_price !== course.price.actual_price && (
                <p className="mt-1 text-sm text-muted-foreground line-through">
                  {formatPrice(
                    course.price.actual_price,
                    course.price.currency,
                  )}
                </p>
              )}

            <dl className="mt-5 space-y-2 text-sm">
              {duration && (
                <div className="flex justify-between gap-4">
                  <dt className="text-muted-foreground">Duration</dt>
                  <dd>{duration}</dd>
                </div>
              )}

              {course.lesson_count > 0 && (
                <div className="flex justify-between gap-4">
                  <dt className="text-muted-foreground">Lessons</dt>
                  <dd>{course.lesson_count}</dd>
                </div>
              )}
            </dl>

            <div className="mt-6">
              <Button href={`/enrol/${course.slug}`}>Enrol now</Button>
            </div>

            <p className="mt-3 text-xs text-muted-foreground">
              You can pay as a guest without signing in. Your student account can be created after payment.
            </p>
          </div>
        </aside>
      </div>

      <JsonLd data={[courseSchema(course), breadcrumbSchema(trail)]} />
    </Container>
  );
}


