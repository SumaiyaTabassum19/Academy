import type { Metadata } from 'next';
import Link from 'next/link';

import { Breadcrumbs, Container, EmptyState, SectionHeading, Badge } from '@/components/ui';
import { JsonLd } from '@/components/jsonld';
import { listConsultancyProfiles } from '@/lib/api';
import { breadcrumbSchema } from '@/lib/schema';

export const metadata: Metadata = {
  title: 'Our Consultants',
  description: 'Meet MTNS Academy consultants and explore their expertise, experience, and study-abroad guidance.',
  alternates: { canonical: '/consultancy' },
};

export const revalidate = 300;

const TRAIL = [
  { name: 'Home', path: '/' },
  { name: 'Consultancy', path: '/consultancy' },
];

export default async function ConsultancyPage({
  searchParams,
}: {
  searchParams: Promise<{
    search?: string;
    country?: string;
    university?: string;
    specialization?: string;
    sort_by?: 'featured' | 'experience' | 'name';
    offset?: string;
  }>;
}) {
  const params = await searchParams;
  const offset = Math.max(0, Number(params.offset) || 0);
  const limit = 12;

  const result = await listConsultancyProfiles({
    search: params.search,
    country: params.country,
    university: params.university,
    specialization: params.specialization,
    sort_by: params.sort_by ?? 'featured',
    offset,
    limit,
  });

  function pageUrl(nextOffset: number) {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.country) query.set('country', params.country);
    if (params.university) query.set('university', params.university);
    if (params.specialization) query.set('specialization', params.specialization);
    if (params.sort_by) query.set('sort_by', params.sort_by);
    if (nextOffset > 0) query.set('offset', String(nextOffset));
    const encoded = query.toString();
    return `/consultancy${encoded ? `?${encoded}` : ''}`;
  }

  return (
    <Container className="py-12">
      <Breadcrumbs trail={TRAIL} />

      <div className="mt-6">
        <SectionHeading
          title="Meet Our Consultants"
          description="Explore experienced professionals who can guide you through your academic and study-abroad journey."
        />
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <Link
          href="/consultancy/apply"
          className="mtns-cta inline-flex items-center justify-center"
        >
          Apply for Consultancy
        </Link>
        <p className="text-sm text-muted-foreground">
          Choose your consultant and service, then submit one application.
        </p>
      </div>

      <form action="/consultancy" method="GET" className="mt-8 grid min-w-0 gap-3 rounded-[--radius-DEFAULT] border border-border bg-card p-4 sm:p-5 sm:grid-cols-2 lg:grid-cols-5">
        <input
          name="search"
          defaultValue={params.search}
          placeholder="Search consultants"
          className="min-w-0 rounded-md border border-border bg-background px-3 py-2 text-sm"
        />
        <input
          name="country"
          defaultValue={params.country}
          placeholder="Country"
          className="min-w-0 rounded-md border border-border bg-background px-3 py-2 text-sm"
        />
        <input
          name="university"
          defaultValue={params.university}
          placeholder="University"
          className="min-w-0 rounded-md border border-border bg-background px-3 py-2 text-sm"
        />
        <input
          name="specialization"
          defaultValue={params.specialization}
          placeholder="Specialization"
          className="min-w-0 rounded-md border border-border bg-background px-3 py-2 text-sm"
        />
        <select
          name="sort_by"
          defaultValue={params.sort_by ?? 'featured'}
          className="rounded-md border border-border bg-background px-3 py-2 text-sm"
        >
          <option value="featured">Featured first</option>
          <option value="experience">Experience</option>
          <option value="name">Name</option>
        </select>
        <div className="flex gap-2 sm:col-span-2 lg:col-span-5">
          <button type="submit" className="mtns-cta rounded-md px-5 py-2 text-sm font-medium">
            Search
          </button>
          <Link href="/consultancy" className="mtns-cta rounded-md px-5 py-2 text-sm">
            Clear filters
          </Link>
        </div>
      </form>

      <div className="mt-8 flex items-center justify-between">
        <p className="text-sm text-muted-foreground">
          {result.total} consultant{result.total === 1 ? '' : 's'} found
        </p>
      </div>

      {result.items.length > 0 ? (
        <div className="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {result.items.map(profile => (
            <article key={profile.slug} className="flex flex-col overflow-hidden rounded-[--radius-DEFAULT] border border-border bg-card">
              {profile.photo_url ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={profile.photo_url} alt={profile.display_name} className="h-56 w-full object-cover" />
              ) : (
                <div className="flex h-56 items-center justify-center bg-muted text-5xl font-semibold text-muted-foreground">
                  {profile.display_name.charAt(0).toUpperCase()}
                </div>
              )}
              <div className="flex flex-1 flex-col p-5">
                <div className="flex flex-wrap gap-2">
                  {profile.is_featured && <Badge>Featured</Badge>}
                  <Badge>{profile.years_experience} years experience</Badge>
                </div>
                <h2 className="mt-3 text-lg font-semibold">{profile.display_name}</h2>
                <p className="mt-1 text-sm text-primary">{profile.professional_title}</p>
                {profile.current_position && (
                  <p className="mt-2 text-sm text-muted-foreground">{profile.current_position}</p>
                )}
                {profile.organization && (
                  <p className="text-sm text-muted-foreground">{profile.organization}</p>
                )}
                {profile.specializations.length > 0 && (
                  <p className="mt-3 text-sm text-muted-foreground">
                    {profile.specializations.slice(0, 3).join(' · ')}
                  </p>
                )}
                <Link
                  href={`/consultancy/${encodeURIComponent(profile.slug)}`}
                  className="mtns-cta mt-auto inline-flex items-center rounded-md px-3 py-2 text-sm font-semibold"
                >
                  View profile →
                </Link>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <div className="mt-8">
          <EmptyState
            title="No consultants found"
            description="There are no published consultant profiles matching your search. Try changing your filters."
          />
        </div>
      )}

      {result.total > limit && (
        <nav aria-label="Consultant pages" className="mt-10 flex items-center justify-between">
          {offset > 0 ? (
            <Link href={pageUrl(Math.max(0, offset - limit))} className="mtns-cta rounded-md px-4 py-2 text-sm">
              Previous
            </Link>
          ) : <span />}
          <span className="text-sm text-muted-foreground">
            Showing {offset + 1}–{Math.min(offset + result.items.length, result.total)} of {result.total}
          </span>
          {offset + limit < result.total ? (
            <Link href={pageUrl(offset + limit)} className="mtns-cta rounded-md px-4 py-2 text-sm">
              Next
            </Link>
          ) : <span />}
        </nav>
      )}

      <JsonLd data={breadcrumbSchema(TRAIL)} />
    </Container>
  );
}

