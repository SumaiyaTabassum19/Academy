import type { MetadataRoute } from 'next';

import { collectAll, listCourses, listPosts } from '@/lib/api';
import { absoluteUrl } from '@/lib/config';

/** Generated from the API rather than maintained by hand, so a published course
 *  is submittable without a deploy.
 *
 *  Regenerated on the catalogue cadence. Checkout, enrolment, and the dashboard
 *  are absent on purpose — they are `noindex`, and listing them here would
 *  contradict that. */
export const revalidate = 300;

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  // Paged, not one large request: the API caps page size at 100 and rejects
  // anything larger, which the fail-soft client would report as an empty
  // sitemap rather than an error.
  const [courses, posts] = await Promise.all([
    collectAll(params => listCourses(params)),
    collectAll(params => listPosts(params)),
  ]);

  if (courses.truncated || posts.truncated) {
    console.warn('sitemap: hit the page cap; some URLs were left out.');
  }

  const staticPages: MetadataRoute.Sitemap = [
    { url: absoluteUrl('/'), changeFrequency: 'daily', priority: 1 },
    { url: absoluteUrl('/courses'), changeFrequency: 'daily', priority: 0.9 },
    { url: absoluteUrl('/blog'), changeFrequency: 'daily', priority: 0.8 },
    { url: absoluteUrl('/counseling'), changeFrequency: 'weekly', priority: 0.8 },
    { url: absoluteUrl('/about'), changeFrequency: 'monthly', priority: 0.5 },
    { url: absoluteUrl('/it-services'), changeFrequency: 'weekly', priority: 0.8 },
    { url: absoluteUrl('/it-services/portfolio'), changeFrequency: 'monthly', priority: 0.6 },
  ];

  return [
    ...staticPages,
    ...courses.items.map(course => ({
      url: absoluteUrl(`/courses/${course.slug}`),
      lastModified: course.published_at ? new Date(course.published_at) : undefined,
      changeFrequency: 'weekly' as const,
      priority: 0.8,
    })),
    ...posts.items.map(post => ({
      url: absoluteUrl(`/blog/${post.slug}`),
      lastModified: post.published_at ? new Date(post.published_at) : undefined,
      changeFrequency: 'monthly' as const,
      priority: 0.6,
    })),
  ];
}

