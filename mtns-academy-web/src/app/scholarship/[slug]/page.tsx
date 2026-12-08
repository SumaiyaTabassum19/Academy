import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';

import { JsonLd } from '@/components/jsonld';
import { ScholarshipApplication } from '@/components/scholarship-application';
import { Badge, Breadcrumbs, Container } from '@/components/ui';
import { getScholarship } from '@/lib/api';
import { absoluteUrl, SITE_NAME } from '@/lib/config';
import { breadcrumbSchema } from '@/lib/schema';

type Props = { params: Promise<{ slug: string }> };

function formatDate(value?: string | null) {
  if (!value) return 'Not announced';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat('en', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date);
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const scholarship = await getScholarship(slug);

  if (!scholarship) return { title: 'Scholarship Not Found' };

  return {
    title: `${scholarship.title} | ${SITE_NAME}`,
    description: scholarship.summary.slice(0, 160),
    alternates: {
      canonical: `/scholarship/${encodeURIComponent(scholarship.slug)}`,
    },
    openGraph: {
      title: `${scholarship.title} | ${SITE_NAME}`,
      description: scholarship.summary,
    },
  };
}

function ContentSection({
  title,
  items,
}: {
  title: string;
  items: string[];
}) {
  if (items.length === 0) return null;

  return (
    <section className="mt-9">
      <h2 className="text-xl font-semibold">{title}</h2>
      <ul className="mt-4 space-y-3">
        {items.map((item, index) => (
          <li key={`${title}-${index}`} className="flex gap-3 text-sm leading-6 text-muted-foreground">
            <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default async function ScholarshipDetailPage({ params }: Props) {
  const { slug } = await params;
  const scholarship = await getScholarship(slug);

  if (!scholarship) notFound();

  const trail = [
    { name: 'Home', path: '/' },
    { name: 'Scholarships', path: '/scholarships' },
    {
      name: scholarship.title,
      path: `/scholarship/${encodeURIComponent(scholarship.slug)}`,
    },
  ];

  const scholarshipSchema = {
    '@context': 'https://schema.org',
    '@type': 'EducationalOccupationalProgram',
    name: scholarship.title,
    description: scholarship.summary,
    provider: {
      '@type': 'Organization',
      name: scholarship.provider,
    },
    educationalCredentialAwarded: scholarship.degree_levels,
    timeRequired: scholarship.start_date ?? undefined,
    url: absoluteUrl(`/scholarship/${encodeURIComponent(scholarship.slug)}`),
  };

  return (
    <Container className="py-12">
      <Breadcrumbs trail={trail} />

      <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
        <main>
          <div className="flex flex-wrap gap-2">
            <Badge>{scholarship.country}</Badge>
            <Badge>{scholarship.funding_type}</Badge>
            {scholarship.is_featured && <Badge>Featured opportunity</Badge>}
          </div>

          <p className="mt-5 text-sm font-medium text-primary">{scholarship.provider}</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">
            {scholarship.title}
          </h1>
          <p className="mt-4 text-base leading-7 text-muted-foreground">
            {scholarship.summary}
          </p>

          {scholarship.description && (
            <section className="mt-9">
              <h2 className="text-xl font-semibold">Overview</h2>
              <p className="mt-3 whitespace-pre-line text-sm leading-7 text-muted-foreground">
                {scholarship.description}
              </p>
            </section>
          )}

          <ContentSection title="Benefits and Funding" items={scholarship.benefits} />
          <ContentSection title="Eligibility Requirements" items={scholarship.eligibility} />
          <ContentSection title="Required Documents" items={scholarship.required_documents} />
          <ContentSection title="How to Apply" items={scholarship.application_steps} />
          <ScholarshipApplication scholarshipUuid={scholarship.uuid} />

          {scholarship.faqs.length > 0 && (
            <section className="mt-10">
              <h2 className="text-xl font-semibold">Frequently Asked Questions</h2>
              <div className="mt-4 space-y-4">
                {scholarship.faqs.map((faq, index) => (
                  <details
                    key={`${faq.question}-${index}`}
                    className="rounded-[--radius-DEFAULT] border border-border p-4"
                  >
                    <summary className="cursor-pointer font-medium">
                      {faq.question}
                    </summary>
                    <p className="mt-3 text-sm leading-6 text-muted-foreground">
                      {faq.answer}
                    </p>
                  </details>
                ))}
              </div>
            </section>
          )}

          <Link
            href="/scholarships"
            className="mt-10 inline-flex text-sm font-medium text-primary hover:underline"
          >
            ← Back to all scholarships
          </Link>
        </main>

        <aside className="h-fit rounded-[--radius-DEFAULT] border border-border bg-card p-6 lg:sticky lg:top-24">
          <h2 className="text-lg font-semibold">Scholarship Information</h2>

          <dl className="mt-5 space-y-4 text-sm">
            <div>
              <dt className="text-muted-foreground">Country</dt>
              <dd className="mt-1 font-medium">{scholarship.country}</dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Funding</dt>
              <dd className="mt-1 font-medium">{scholarship.funding_type}</dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Degree levels</dt>
              <dd className="mt-1 font-medium">
                {scholarship.degree_levels.join(', ') || 'Not specified'}
              </dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Eligible nationalities</dt>
              <dd className="mt-1 font-medium">
                {scholarship.eligible_nationalities.join(', ') || 'Not specified'}
              </dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Fields of study</dt>
              <dd className="mt-1 font-medium">
                {scholarship.fields_of_study.join(', ') || 'Not specified'}
              </dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Application deadline</dt>
              <dd className="mt-1 font-medium">{formatDate(scholarship.deadline)}</dd>
            </div>
            {scholarship.start_date && (
              <div>
                <dt className="text-muted-foreground">Program start</dt>
                <dd className="mt-1 font-medium">{formatDate(scholarship.start_date)}</dd>
              </div>
            )}
          </dl>

          {scholarship.application_url && (
            <a
              href={scholarship.application_url}
              target="_blank"
              rel="noopener noreferrer"
              className="mtns-cta mt-7 inline-flex w-full items-center justify-center rounded-md px-5 py-3 text-sm font-medium"
            >
              Apply Now
            </a>
          )}

          {scholarship.official_url && (
            <a
              href={scholarship.official_url}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-3 inline-flex w-full items-center justify-center rounded-md border border-border px-5 py-3 text-sm font-medium hover:bg-accent"
            >
              Official Website
            </a>
          )}
        </aside>
      </div>

      <JsonLd data={breadcrumbSchema(trail)} />
      <JsonLd data={scholarshipSchema} />
    </Container>
  );
}
