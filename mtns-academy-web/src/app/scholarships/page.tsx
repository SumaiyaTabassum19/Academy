import type { Metadata } from 'next';
import Link from 'next/link';
import ScholarshipHeroSlider from '@/components/scholarship-hero-slider';

import { Badge, Container, EmptyState } from '@/components/ui';
import { listScholarships } from '@/lib/api';

export const metadata: Metadata = {
  title: 'Scholarship Opportunities',
  description:
    'Explore scholarship opportunities, funding options, eligibility requirements, and application deadlines with MTNS Academy.',
  alternates: { canonical: '/scholarships' },
};

export const revalidate = 300;


const DEGREE_OPTIONS = [
  'BSc', 'MD', 'MSc', 'MSc & Ph.D', 'Ph.D', 'Postdoctoral',
];

const NATIONALITY_OPTIONS = [
  'Developing countries', 'Non-EU Doctors', 'Palestine', 'Some countries',
  'Sudan', 'Syria', 'Yemen',
];

const FUNDING_OPTIONS = [
  '5000 euro', 'FREE', 'Fully Funded', 'FullyFunded', 'Funded',
  'Sala', 'Self Funded', 'Self Funding',
];

const COUNTRY_OPTIONS = [
  'Australia', 'Austria', 'Azerbaijan', 'Belgium', 'Brunei', 'Canada',
  'China', 'Czech', 'Denmark', 'Estonia', 'Europe', 'Finland', 'France',
  'Germany', 'Germany, USA, United Kingdom, France, Spain, Netherlands',
  'Globally', 'Hong Kong', 'Hungary', 'India', 'Indonesia', 'Iraq',
  'Ireland', 'Italy', 'Italy, Norway, Spain, Netherlands', 'Japan',
  'Jordan', 'Kazakhstan', 'Latvia', 'Lebanon, Egypt', 'Malaysia', 'Malta',
  'Mexico', 'Multiple', 'Netherlands', 'New Zealand', 'Qatar', 'Romania',
  'Russia', 'Saudi Arabia', 'Singapore', 'Slovakia', 'South Korea', 'Spain',
  'Sweden', 'Switzerland', 'Taiwan', 'Thailand', 'TÃƒÆ’Ã‚Â¼rkiye', 'UAE',
  'United Kingdom', 'USA', 'USA, Jordan', 'Worlwide',
];

const OPPORTUNITY_OPTIONS = [
  'Career Opportunity', 'Fellowship', 'Freelance', 'Immigration',
  'Internship', 'PhD Positions', 'Qualification Recognition', 'Scholarship',
];

function formatDate(value?: string | null) {
  if (!value) return 'Not announced';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat('en', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date);
}

export default async function ScholarshipsPage({
  searchParams,
}: {
  searchParams: Promise<{
    search?: string;
    country?: string;
    funding_type?: string;
    degree_level?: string;
    nationality?: string;
    opportunity_type?: string;
    offset?: string;
  }>;
}) {
  const params = await searchParams;
  const offset = Math.max(0, Number(params.offset) || 0);
  const limit = 12;

  const result = await listScholarships({
    search: params.search,
    country: params.country,
    funding_type: params.funding_type,
    degree_level: params.degree_level,
    nationality: params.nationality,
    opportunity_type: params.opportunity_type,
    offset,
    limit,
  });

  function pageUrl(nextOffset: number) {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.country) query.set('country', params.country);
    if (params.funding_type) query.set('funding_type', params.funding_type);
    if (params.degree_level) query.set('degree_level', params.degree_level);
    if (params.nationality) query.set('nationality', params.nationality);
    if (params.opportunity_type) query.set('opportunity_type', params.opportunity_type);
    if (nextOffset > 0) query.set('offset', String(nextOffset));
    const encoded = query.toString();
    return `/scholarships${encoded ? `?${encoded}` : ''}`;
  }

  const selectClass =
    'min-w-0 w-full rounded-md border border-border bg-background px-3 py-2 text-sm';

  return (
    <>
      <ScholarshipHeroSlider />
      <Container className="py-7 sm:py-10">

      <section className="mt-12 mb-8">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div className="max-w-2xl">
            <p className="text-xs font-bold tracking-[0.2em] text-primary">
              EXPLORE YOUR POSSIBILITIES
            </p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
              Find the opportunity that moves you forward
            </h2>
            <p className="mt-3 text-sm leading-7 text-muted-foreground sm:text-base">
              Discover funding opportunities for your next academic step.
              Compare eligibility, funding options, destinations and deadlines.
            </p>
          </div>
          <span className="shrink-0 rounded-full border border-border bg-card px-4 py-2 text-xs font-semibold text-muted-foreground">
            Updated opportunities
          </span>
        </div>
      </section>

      <form action="/scholarships"
        method="GET"
        id="scholarship-filters"
        className="mt-8 grid gap-5 rounded-3xl border border-border bg-card p-5 shadow-sm sm:grid-cols-2 sm:p-7 lg:grid-cols-3"
      >
        <div className="min-w-0">
          <label htmlFor="scholarship-search" className="mb-2 block text-sm font-semibold text-foreground">
            Search
          </label>
          <input
            id="scholarship-search"
            name="search"
            defaultValue={params.search}
            placeholder="Search scholarships"
            className={selectClass}
          />
        </div>

        <div>
          <label htmlFor="degree_level" className="mb-2 block text-sm font-semibold text-foreground">
            Degree of Study
          </label>
          <select id="degree_level" name="degree_level" defaultValue={params.degree_level ?? ''} className={selectClass}>
            <option value="">All</option>
            {DEGREE_OPTIONS.map(option => <option key={option} value={option}>{option}</option>)}
          </select>
        </div>

        <div>
          <label htmlFor="nationality" className="mb-2 block text-sm font-semibold text-foreground">
            Nationality
          </label>
          <select id="nationality" name="nationality" defaultValue={params.nationality ?? ''} className={selectClass}>
            <option value="">All</option>
            {NATIONALITY_OPTIONS.map(option => <option key={option} value={option}>{option}</option>)}
          </select>
        </div>

        <div>
          <label htmlFor="funding_type" className="mb-2 block text-sm font-semibold text-foreground">
            Funding
          </label>
          <select id="funding_type" name="funding_type" defaultValue={params.funding_type ?? ''} className={selectClass}>
            <option value="">All</option>
            {FUNDING_OPTIONS.map(option => <option key={option} value={option}>{option}</option>)}
          </select>
        </div>

        <div>
          <label htmlFor="country" className="mb-2 block text-sm font-semibold text-foreground">
            Country
          </label>
          <select id="country" name="country" defaultValue={params.country ?? ''} className={selectClass}>
            <option value="">All</option>
            {COUNTRY_OPTIONS.map(option => <option key={option} value={option}>{option}</option>)}
          </select>
        </div>

        <div>
          <label htmlFor="opportunity_type" className="mb-2 block text-sm font-semibold text-foreground">
            Opportunity Type
          </label>
          <select id="opportunity_type" name="opportunity_type" defaultValue={params.opportunity_type ?? ''} className={selectClass}>
            <option value="">All</option>
            {OPPORTUNITY_OPTIONS.map(option => <option key={option} value={option}>{option}</option>)}
          </select>
        </div>

        <div className="flex flex-wrap gap-2 sm:col-span-2 lg:col-span-3">
          <button
            type="submit"
            className="min-h-11 rounded-xl bg-primary px-6 py-3 text-sm font-bold text-primary-foreground shadow-sm transition hover:opacity-90"
          >
            Apply Filters
          </button>
          <Link
            href="/scholarships"
            className="inline-flex min-h-11 items-center rounded-xl border border-border px-6 py-3 text-sm font-semibold transition hover:bg-muted"
          >
            Reset
          </Link>
        </div>
      </form>

      <div id="scholarship-list" className="mt-12 flex flex-wrap items-end justify-between gap-3">
        <div><p className="text-xs font-bold tracking-[0.18em] text-primary">FIND YOUR NEXT STEP</p><h2 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">Available opportunities</h2></div>
        <p className="text-sm text-slate-600">
          {result.total} scholarship{result.total === 1 ? '' : 's'} found
        </p>
      </div>

      {result.items.length > 0 ? (
        <div className="mt-7 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {result.items.map(scholarship => (
            <article
              key={scholarship.uuid}
              className="group relative flex flex-col overflow-hidden rounded-[1.75rem] border border-[#e5e9df] bg-gradient-to-br from-white via-[#fdfdf9] to-[#f0f5ed] p-6 text-slate-900 shadow-[0_8px_30px_rgba(25,55,39,0.07)] transition-all duration-300 border-t-4 border-t-[#c6a45b] hover:-translate-y-2 hover:border-[#b9c9b6] hover:shadow-[0_20px_45px_rgba(25,55,39,0.14)]"
            >
              <div className="flex flex-wrap gap-2">
                {scholarship.is_featured && <Badge>Featured</Badge>}
                <Badge>{scholarship.funding_type}</Badge>
              </div>

              <p className="mt-4 text-xs font-bold uppercase tracking-[0.16em] text-[#26704b]">
                {scholarship.provider}
              </p>
              <h3 className="mt-2 text-xl font-bold leading-snug text-slate-900 transition group-hover:text-[#26704b]">
                {scholarship.title}
              </h3>
              <p className="mt-2 text-sm text-slate-600">
                {scholarship.country}
              </p>
              <p className="mt-3 line-clamp-3 text-sm leading-7 text-slate-600">
                {scholarship.summary}
              </p>

              {scholarship.degree_levels.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-2">
                  {scholarship.degree_levels.slice(0, 3).map(level => (
                    <Badge key={level}>{level}</Badge>
                  ))}
                </div>
              )}

              <div className="mt-5 mt-2 rounded-xl border border-[#e8ede4] bg-white/75 p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Application deadline</p>
                <p className="mt-1 text-sm font-medium">
                  {formatDate(scholarship.deadline)}
                </p>
              </div>

              <Link
                href={`/scholarship/${encodeURIComponent(scholarship.slug)}`}
                className="mt-auto flex min-h-12 items-center justify-between rounded-xl border border-primary bg-primary px-5 py-3.5 text-sm font-bold !text-primary-foreground shadow-md transition-all duration-300 hover:-translate-y-0.5 hover:opacity-90 hover:shadow-lg"
              >
                View scholarship details <span aria-hidden="true">&#8594;</span>
              </Link>
            </article>
          ))}
        </div>
      ) : (
        <div className="mt-6">
          <EmptyState
            title="Scholarships are coming soon"
            description="Published scholarship opportunities will appear here. Please check again soon."
          />
        </div>
      )}

      {result.total > limit && (
        <nav aria-label="Scholarship pages" className="mt-10 flex items-center justify-between">
          {offset > 0 ? (
            <Link
              href={pageUrl(Math.max(0, offset - limit))}
              className="rounded-md border border-border px-4 py-2 text-sm"
            >
              Previous
            </Link>
          ) : <span />}
          <span className="text-sm text-slate-600">
            Showing {result.total === 0 ? 0 : offset + 1}ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“{Math.min(offset + result.items.length, result.total)} of {result.total}
          </span>
          {offset + limit < result.total ? (
            <Link
              href={pageUrl(offset + limit)}
              className="rounded-md border border-border px-4 py-2 text-sm"
            >
              Next
            </Link>
          ) : <span />}
        </nav>
      )}

      </Container>
    </>
  );
}
