import type { Metadata } from 'next';
import Link from 'next/link';

import { CourseCard } from '@/components/course-card';
import { Breadcrumbs, Container, EmptyState, SectionHeading } from '@/components/ui';
import { JsonLd } from '@/components/jsonld';
import { listCourseCategories, listCourses } from '@/lib/api';
import { breadcrumbSchema } from '@/lib/schema';

export const metadata: Metadata = {
  title: 'Courses',
  description: 'Browse every published course across our academic and professional tracks.',
  alternates: { canonical: '/courses' },
};

export const revalidate = 300; // CATALOG_REVALIDATE; must be a literal for Next to read it

const TRAIL = [
  { name: 'Home', path: '/' },
  { name: 'Courses', path: '/courses' },
];

export default async function CoursesPage({
  searchParams,
}: {
  searchParams: Promise<{ category?: string; search?: string }>;
}) {
  const { category, search } = await searchParams;
  const [courses, categories] = await Promise.all([
    listCourses({ category, search, limit: 24 }),
    listCourseCategories({ limit: 24 }),
  ]);

  const active = categories.items.find(c => c.slug === category);

  return (
    <Container className="py-12">
      <Breadcrumbs trail={TRAIL} />

      <div className="mt-6">
        <SectionHeading
          title={active ? active.name : 'Courses'}
          description={
            active?.description ??
            `${courses.total} course${courses.total === 1 ? '' : 's'} available.`
          }
        />
      </div>

      {/* Filtering is plain links, not a client component: it keeps every filtered
          view its own cacheable, crawlable, shareable URL. */}
      <nav aria-label="Filter by category" className="mt-8 flex flex-wrap gap-2">
        <Link
          href="/courses"
          aria-current={category ? undefined : 'page'}
          className={`mtns-cta rounded-full border px-4 py-1.5 text-sm ${
            category ? 'border-border hover:bg-accent' : 'border-primary bg-primary text-primary-foreground'
          }`}
        >
          All
        </Link>
        {categories.items.map(item => (
          <Link
            key={item.slug}
            href={`/courses?category=${encodeURIComponent(item.slug)}`}
            aria-current={category === item.slug ? 'page' : undefined}
            className={`mtns-cta rounded-full border px-4 py-1.5 text-sm ${
              category === item.slug
                ? 'border-primary bg-primary text-primary-foreground'
                : 'border-border hover:bg-accent'
            }`}
          >
            {item.name}
          </Link>
        ))}
      </nav>

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {courses.items.map(course => (
          <CourseCard key={course.uuid} course={course} />
        ))}
      </div>

      {courses.items.length === 0 && (
        <div className="mt-8">
          <EmptyState
            title="Nothing here yet"
            description={
              search || category
                ? 'No course matches that filter. Try another category.'
                : 'New courses appear here as they go live.'
            }
          />
        </div>
      )}

      <JsonLd data={breadcrumbSchema(TRAIL)} />
    </Container>
  );
}
