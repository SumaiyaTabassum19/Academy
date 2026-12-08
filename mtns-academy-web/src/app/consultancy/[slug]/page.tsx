import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { Breadcrumbs, Badge, Container } from '@/components/ui';
import { JsonLd } from '@/components/jsonld';
import { getConsultancyProfile } from '@/lib/api';
import { absoluteUrl, SITE_NAME } from '@/lib/config';
import { breadcrumbSchema } from '@/lib/schema';

type Props = { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const profile = await getConsultancyProfile(slug);

  if (!profile) return { title: 'Consultant Not Found' };

  return {
    title: `${profile.display_name} | ${SITE_NAME}`,
    description:
      profile.bio?.slice(0, 160) ??
      `${profile.professional_title} at ${SITE_NAME}.`,
    alternates: {
      canonical: `/consultancy/${encodeURIComponent(profile.slug)}`,
    },
    openGraph: {
      title: `${profile.display_name} | ${SITE_NAME}`,
      description: profile.professional_title,
      images: profile.photo_url ? [profile.photo_url] : [],
    },
  };
}

export default async function ConsultantDetailPage({ params }: Props) {
  const { slug } = await params;
  const profile = await getConsultancyProfile(slug);

  if (!profile) notFound();

  const trail = [
    { name: 'Home', path: '/' },
    { name: 'Consultancy', path: '/consultancy' },
    {
      name: profile.display_name,
      path: `/consultancy/${encodeURIComponent(profile.slug)}`,
    },
  ];

  const expertiseGroups = [
    {
      title: 'Areas of Expertise',
      subtitle: 'Specializations and professional guidance',
      values: profile.specializations,
    },
    {
      title: 'Countries',
      subtitle: 'Study destinations and country-specific guidance',
      values: profile.countries,
    },
    {
      title: 'Universities',
      subtitle: 'University-related knowledge and guidance',
      values: profile.universities,
    },
    {
      title: 'Languages',
      subtitle: 'Languages available for communication',
      values: profile.languages,
    },
  ].filter((group) => group.values.length > 0);

  function ServiceTopicIcon({ name }: { name: string }) {
  const paths: Record<string, string> = {
    essay: 'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6 M8 13h8 M8 17h8',
    roadmap: 'M3 7h5l3 5h5l5 5 M17 13l4 4-4 4 M3 7l4-4 M3 7l4 4',
    globe: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z M2 12h20 M12 2a15 15 0 0 1 0 20 M12 2a15 15 0 0 0 0 20',
    scholarship: 'M22 10 12 5 2 10l10 5 10-5z M6 12v5c4 3 8 3 12 0v-5 M22 10v6',
    career: 'M3 7h18v13H3z M8 7V4h8v3 M3 12h18 M10 12v2h4v-2',
    resume: 'M6 2h9l5 5v15H6z M14 2v6h6 M9 13h8 M9 17h8',
    statement: 'M4 20l4-.8L19 8a2.1 2.1 0 0 0-3-3L5 16z M14 7l3 3 M4 20h16',
    letter: 'M3 5h18v14H3z M3 6l9 7 9-7',
    university: 'M2 9 12 3l10 6-10 6z M6 11v7h12v-7 M3 21h18 M10 18v-4h4v4',
    default: 'M12 3v18 M3 12h18 M5.6 5.6l12.8 12.8 M18.4 5.6 5.6 18.4',
  };

  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-12 w-12"
    >
      <path d={paths[name] ?? paths.default} />
    </svg>
  );
}

const serviceIconByName: Record<string, string> = {
  'Essay Review': 'essay',
  Roadmap: 'roadmap',
  'Life Abroad': 'globe',
  Scholarships: 'scholarship',
  'Abroad Career': 'career',
  'Resume Review': 'resume',
  'Personal Statement': 'statement',
  'Recommendation Letters': 'letter',
  'University Application': 'university',
};

const serviceTopics = (
  (profile as typeof profile & {
    services?: {
      name: string;
      slug: string;
      description?: string | null;
    }[];
  }).services ?? []
).map((service) => ({
  title: service.name,
  description: service.description ?? '',
  icon: serviceIconByName[service.name] ?? 'default',
  slug: service.slug,
}));

const personSchema = {
    '@context': 'https://schema.org',
    '@type': 'Person',
    name: profile.display_name,
    jobTitle: profile.professional_title,
    description: profile.bio ?? undefined,
    image: profile.photo_url ?? undefined,
    worksFor: profile.organization
      ? { '@type': 'Organization', name: profile.organization }
      : undefined,
    url: absoluteUrl(
      `/consultancy/${encodeURIComponent(profile.slug)}`,
    ),
  };

  return (
    <main className="pb-20">
      <Container className="pt-8">
        <Breadcrumbs trail={trail} />

        {/* Profile Hero */}
        <section className="relative mt-8 overflow-hidden rounded-3xl border border-border bg-card">
          <div className="absolute inset-x-0 top-0 h-2 bg-gradient-to-r from-primary via-[var(--palette-rose)] to-[var(--palette-blush)]" />

          <div className="grid gap-8 p-6 sm:p-9 lg:grid-cols-[300px_1fr] lg:items-center lg:gap-12 lg:p-12">
            <div className="mx-auto w-full max-w-[300px]">
              <div className="overflow-hidden rounded-2xl border border-border bg-muted shadow-sm">
                {profile.photo_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={profile.photo_url}
                    alt={profile.display_name}
                    className="aspect-[4/5] w-full object-cover"
                  />
                ) : (
                  <div className="flex aspect-[4/5] items-center justify-center text-8xl font-bold text-muted-foreground">
                    {profile.display_name.charAt(0).toUpperCase()}
                  </div>
                )}
              </div>

              {profile.is_featured && (
                <div className="mt-4 text-center">
                  <Badge>Featured Consultant</Badge>
                </div>
              )}
            </div>

            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-accent px-3 py-1.5 text-xs font-semibold text-primary dark:border-border dark:bg-accent dark:text-accent-foreground">
                <span className="h-2 w-2 rounded-full bg-accent0" />
                MTNS Academy Consultant
              </div>

              <h1 className="mt-5 text-3xl font-bold tracking-tight sm:text-4xl lg:text-5xl">
                {profile.display_name}
              </h1>

              <p className="mt-4 text-lg font-medium leading-relaxed text-muted-foreground sm:text-xl">
                {profile.professional_title}
              </p>

              <div className="mt-6 flex flex-wrap gap-2">
                <div className="rounded-xl border border-border bg-background px-4 py-3">
                  <p className="text-2xl font-bold text-primary">
                    {profile.years_experience}+
                  </p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Years Experience
                  </p>
                </div>

                {profile.current_position && (
                  <div className="min-w-36 rounded-xl border border-border bg-background px-4 py-3">
                    <p className="text-sm font-semibold">
                      Current Position
                    </p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {profile.current_position}
                    </p>
                  </div>
                )}

                {profile.organization && (
                  <div className="min-w-36 rounded-xl border border-border bg-background px-4 py-3">
                    <p className="text-sm font-semibold">
                      Organization
                    </p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {profile.organization}
                    </p>
                  </div>
                )}
              </div>

              <div className="mt-8 flex flex-wrap gap-3">
                <Link
                  href={`/consultancy/apply?consultant=${encodeURIComponent(profile.slug)}`}
                  className="mtns-cta inline-flex items-center justify-center rounded-lg border-2 border-primary bg-card px-6 py-3 text-sm font-semibold text-primary transition-colors hover:bg-primary hover:text-primary-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                >
                  Apply with this Consultant
                  <span className="ml-2" aria-hidden="true">→</span>
                </Link>

                <Link
                  href="/consultancy"
                  className="inline-flex items-center justify-center rounded-lg border border-border px-6 py-3 text-sm font-semibold text-foreground transition-colors hover:border-primary hover:text-primary"
                >
                  All Consultants
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* My Story */}
        {profile.bio && (
          <section className="mt-14">
            <div className="max-w-3xl">
              <p className="text-sm font-bold uppercase tracking-[0.18em] text-primary">
                Get to Know Your Consultant
              </p>
              <h2 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
                My Story
              </h2>
              <div className="mt-6 rounded-2xl border border-border bg-card p-6 sm:p-8">
                <p className="whitespace-pre-line text-base leading-8 text-muted-foreground">
                  {profile.bio}
                </p>
              </div>
            </div>
          </section>
        )}

        {/* Expertise */}
        {expertiseGroups.length > 0 && (
          <section className="mt-16">
            <div className="max-w-2xl">
              <p className="text-sm font-bold uppercase tracking-[0.18em] text-primary">
                Knowledge & Experience
              </p>
              <h2 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
                My Expertise
              </h2>
              <p className="mt-3 leading-7 text-muted-foreground">
                Explore the areas where this consultant can share knowledge,
                experience and practical guidance.
              </p>
            </div>

            <div className="mt-8 grid gap-5 sm:grid-cols-2">
              {expertiseGroups.map((group, index) => (
                <article
                  key={group.title}
                  className="rounded-2xl border border-border bg-card p-6 transition-all duration-200 hover:-translate-y-1 hover:border-primary/40 hover:shadow-lg"
                >
                  <div className="flex items-start gap-4">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-accent text-lg font-bold text-primary dark:bg-accent dark:text-accent-foreground">
                      {String(index + 1).padStart(2, '0')}
                    </div>
                    <div>
                      <h3 className="text-lg font-bold">{group.title}</h3>
                      <p className="mt-1 text-sm leading-6 text-muted-foreground">
                        {group.subtitle}
                      </p>
                    </div>
                  </div>

                  <div className="mt-5 flex flex-wrap gap-2">
                    {group.values.map((value) => (
                      <span
                        key={value}
                        className="rounded-full border border-primary/30 bg-accent px-3 py-1.5 text-sm font-medium text-primary dark:border-border dark:bg-accent dark:text-accent-foreground"
                      >
                        {value}
                      </span>
                    ))}
                  </div>
                </article>
              ))}
            </div>
          </section>
        )}

        {/* How I Can Help */}
        <section id="mentor-services" className="mt-16 rounded-3xl border border-border bg-card p-6 shadow-sm sm:p-8">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.16em] text-primary">
              Personalized Mentorship
            </p>
            <h2 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">
              How I Can Help
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              {serviceTopics.length} consultancy services available
            </p>
          </div>

          <div className="mt-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {serviceTopics.map((topic) => (
              <article
                key={topic.slug}
                className="group relative flex min-h-[180px] flex-col overflow-hidden rounded-2xl border border-border bg-background p-5 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-primary/40 hover:shadow-md"
              >
                <span
                  aria-hidden="true"
                  className="pointer-events-none absolute bottom-3 right-4 text-5xl font-light text-muted-foreground/15 transition-colors group-hover:text-primary/20"
                >
                  <ServiceTopicIcon name={topic.icon} />
                </span>

                <h3 className="relative z-10 text-base font-bold">
                  {topic.title}
                </h3>

                <p className="relative z-10 mt-2 max-w-[90%] text-sm leading-6 text-muted-foreground">
                  {topic.description}
                </p>

                <div className="relative z-10 mt-auto pt-5">
                  <Link
                    href={`/consultancy/apply?consultant=${encodeURIComponent(profile.slug)}&service=${encodeURIComponent(topic.slug)}`}
                    className="inline-flex items-center gap-2 text-sm font-semibold text-primary transition-all hover:gap-3 hover:text-primary"
                    aria-label={`Apply for ${topic.title} consultancy service`}
                  >
                    Apply now
                  </Link>
                </div>
              </article>
            ))}
          </div>
        </section>

        {/* Bottom navigation */}
        <div className="mt-10 flex flex-wrap items-center justify-between gap-4 border-t border-border pt-7">
          <p className="text-sm text-muted-foreground">
            Find the right guidance for your next step.
          </p>
          <Link
            href="/consultancy"
            className="text-sm font-semibold text-primary transition-colors hover:text-primary"
          >
            ← Browse All Consultants
          </Link>
        </div>

        <JsonLd data={breadcrumbSchema(trail)} />
        <JsonLd data={personSchema} />
      </Container>
    </main>
  );
}

