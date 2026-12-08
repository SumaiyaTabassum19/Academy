import type { Metadata } from 'next';

import { CourseCard } from '@/components/course-card';
import { itServices } from '@/lib/it-services';
import { rdServices, rdServiceCategories } from '@/lib/rd-services';
import { LatestBlogsSlider } from '@/components/latest-blogs-slider';
import { Button, Container, EmptyState, SectionHeading } from '@/components/ui';
import { getPublicSiteStats, listCourses, listPosts, listScholarships } from '@/lib/api';
import { SITE_DESCRIPTION } from '@/lib/config';
import { AnimatedStatCards } from '@/components/animated-stat-cards';
import { HomeITServicesCarousel } from '@/components/home-it-services-carousel';
import { HomeHorizontalCarousel } from '@/components/home-horizontal-carousel';
import { HomeHeroSlider } from '@/components/home-hero-slider';
import { HomeContactSection } from '@/components/home-contact-section';

export const metadata: Metadata = {
  description: SITE_DESCRIPTION,
  alternates: { canonical: '/' },
};

/** The home page is regenerated on the catalogue's cadence rather than built
 *  once: a newly published course should reach the front page without a deploy.
 *
 *  A literal, not the CATALOG_REVALIDATE constant: Next reads this statically at
 *  build time and silently ignores a segment config it cannot evaluate. */
export const revalidate = 300;

export default async function HomePage() {
  const [courses, posts, scholarships, siteStats] = await Promise.all([
    listCourses({ limit: 6 }),
    listPosts({ limit: 6 }),
    listScholarships({ limit: 1 }),
    getPublicSiteStats(),
  ]);

  const counters = [
    { label: 'Total IT Service', value: itServices.length, icon: 'it-service' as const },
    { label: 'Total R&D Service', value: rdServices.length, icon: 'rd-service' as const },
    { label: 'Total Course', value: courses.total, icon: 'course' as const },
    { label: 'Total Scholarship', value: scholarships.total, icon: 'scholarship' as const },
    { label: 'Total Course Enrolled', value: siteStats?.enrollments_total ?? 0, icon: 'enrolled' as const },
    { label: 'Total Blog', value: posts.total, icon: 'blog' as const },
    { label: 'People Served by IT', value: siteStats?.it_service_people_total ?? 0, icon: 'it-people' as const },
    { label: 'People Served by R&D', value: siteStats?.rd_service_people_total ?? 0, icon: 'rd-people' as const },
  ];

  return (
    <>
      <HomeHeroSlider />

      <section className="bg-transparent text-foreground">
        <Container className="py-8 sm:py-10">
          <h2 className="sr-only">MTNS Academy statistics</h2>
          <AnimatedStatCards stats={counters} />
        </Container>
      </section>
<Container className="py-12">
        <SectionHeading
          title="Featured courses"
          description="Live and self-paced courses across our academic and professional tracks."
          action={{ href: '/courses', label: 'All courses' }}
        />
        <HomeHorizontalCarousel ariaLabel="Featured courses">
          {courses.items.map(course => (
            <CourseCard key={course.uuid} course={course} />
          ))}
        </HomeHorizontalCarousel>
        {courses.items.length === 0 && (
          <div className="mt-8">
            <EmptyState title="No courses published yet" description="New courses appear here as they go live." />
          </div>
        )}
      </Container>

      <section className="border-y border-border bg-muted/30">
        <Container className="py-14 sm:py-16">
          <SectionHeading
            title="IT Services & Technology Solutions"
            description="Explore professional websites, custom applications, education technology, design and technical support."
            action={{ href: '/it-services', label: 'Explore all IT services' }}
          />
          <HomeITServicesCarousel services={itServices} />
          <div className="mt-7">
            <Button href="/it-services">View all IT Services</Button>
          </div>
        </Container>
      </section>
      <section className="border-y border-border bg-muted/30">
        <Container className="py-12 sm:py-14">
          <SectionHeading
            title="Research & Development Services"
            description="Explore our academic research, thesis guidance, data analytics and technology development services."
            action={{ href: '/rd-services', label: 'View All R&D Services' }}
          />

          <HomeHorizontalCarousel ariaLabel="Research and development services">
            {rdServiceCategories.map((category) => {
              const categoryIcons: Record<string, string> = {
                "Thesis & Dissertation": "🎓",
                "Research Design & Literature": "📚",
                "Data & Analytics": "📊",
                "Publication & Academic Quality": "📝",
                "Technology R&D": "💻",
              };

              return (
                <article
                  key={category.title}
                  className="flex h-full flex-col rounded-xl border border-border bg-card p-6 transition hover:-translate-y-1 hover:border-primary/50 hover:shadow-md"
                >
                  <div className="flex items-center gap-4">
  <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-primary/10 text-2xl ring-1 ring-primary/10">
    <span aria-hidden="true">{categoryIcons[category.title] ?? "🔬"}</span>
  </div>
  <h3 className="min-w-0 flex-1 text-lg font-bold leading-snug text-foreground">
    {category.title}
  </h3>
</div>
<p className="mt-4 flex-1 text-sm leading-7 text-muted-foreground">
  {category.description}
</p>

                  <a
                    href={`/rd-services?category=${encodeURIComponent(category.title)}`}
                    className="mtns-cta mt-5 inline-flex w-fit items-center rounded-md px-4 py-2 text-sm font-semibold"
                  >
                    Read More <span className="ml-2" aria-hidden="true">→</span>
                  </a>
                </article>
              );
            })}
          </HomeHorizontalCarousel></Container>
      </section>
      {posts.items.length > 0 && <LatestBlogsSlider posts={posts.items} />}
      <HomeContactSection />
    </>
  );
}


