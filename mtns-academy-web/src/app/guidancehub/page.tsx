import type { Metadata } from 'next';
import Link from 'next/link';

import {
  Badge,
  Container,
  SectionHeading,
} from '@/components/ui';
import { JsonLd } from '@/components/jsonld';
import { listConsultancyProfiles } from '@/lib/api';
import { breadcrumbSchema } from '@/lib/schema';

export const metadata: Metadata = {
  title: 'GuidanceHub',
  description:
    'Explore one-to-one Counseling and Consultancy services at MTNS Academy. Connect with experienced mentors and get personalized academic guidance.',
  alternates: { canonical: '/guidancehub' },
};

export const revalidate = 300;

const TRAIL = [
  { name: 'Home', path: '/' },
  { name: 'GuidanceHub', path: '/guidancehub' },
];

const SERVICES = [
  {
    number: '01',
    title: 'Counseling',
    subtitle: 'One-to-one personalized sessions',
    description:
      'Book a dedicated session with an experienced counselor for admissions planning, subject selection, scholarships and study-abroad preparation.',
    features: [
      'Book available time slots',
      'Online and offline sessions',
      'Free and paid packages',
      'Personalized one-to-one guidance',
    ],
    href: '/counseling',
    action: 'Explore Counseling',
  },
  {
    number: '02',
    title: 'Consultancy',
    subtitle: 'Expert academic and study-abroad support',
    description:
      'Discover experienced consultants and explore their expertise in countries, universities, admissions and international education.',
    features: [
      'Explore consultant profiles',
      'Country and university expertise',
      'Specialization-based discovery',
      'Professional experience and background',
    ],
    href: '/consultancy',
    action: 'Explore Consultancy',
  },
];

export default async function GuidanceHubPage() {
  const result = await listConsultancyProfiles({
    sort_by: 'featured',
    offset: 0,
    limit: 3,
  });

  return (
    <Container className="py-12">
      <nav aria-label="Breadcrumb" className="text-sm text-muted-foreground">
        <Link href="/" className="hover:text-primary">Home</Link>
        <span className="mx-2">/</span>
        <span className="font-medium text-foreground">GuidanceHub</span>
      </nav>

      <section className="mt-8 overflow-hidden rounded-3xl border border-border bg-card">
        <div className="grid gap-8 p-7 sm:p-10 lg:grid-cols-[1.2fr_0.8fr] lg:items-center lg:p-14">
          <div>
            <Badge>MTNS Academy</Badge>
            <h1 className="mt-5 text-4xl font-bold tracking-tight sm:text-5xl">
              Welcome to GuidanceHub
            </h1>
            <p className="mt-5 max-w-2xl text-base leading-8 text-muted-foreground">
              Your unified destination for academic, admissions and
              study-abroad guidance. Connect with experienced professionals
              through personalized Counseling and Consultancy services.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                href="/consultancy"
                className="mtns-cta inline-flex items-center rounded-lg px-5 py-3 text-sm font-semibold"
              >
                Explore Mentors
              </Link>
              <Link
                href="/counseling"
                className="inline-flex items-center rounded-lg border border-border px-5 py-3 text-sm font-semibold transition-colors hover:bg-muted"
              >
                Book a Counseling Session
              </Link>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1">
            <div className="rounded-2xl border border-border bg-background p-5">
              <p className="text-sm font-medium text-primary">Service 01</p>
              <h2 className="mt-2 text-xl font-bold">Counseling</h2>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">
                Personal sessions, scheduled appointments and direct guidance.
              </p>
            </div>
            <div className="rounded-2xl border border-border bg-background p-5">
              <p className="text-sm font-medium text-primary">Service 02</p>
              <h2 className="mt-2 text-xl font-bold">Consultancy</h2>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">
                Explore professionals, expertise and academic guidance.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="mt-16">
        <SectionHeading
          title="Explore Our Services"
          description="Choose the type of guidance that matches your current goals."
        />

        <div className="mt-8 grid gap-6 lg:grid-cols-2">
          {SERVICES.map((service) => (
            <article
              key={service.number}
              className="flex flex-col rounded-2xl border border-border bg-card p-6 sm:p-8"
            >
              <p className="text-sm font-semibold text-primary">
                {service.number} / GUIDANCEHUB SERVICE
              </p>
              <h2 className="mt-4 text-2xl font-bold">{service.title}</h2>
              <p className="mt-1 font-medium text-muted-foreground">
                {service.subtitle}
              </p>
              <p className="mt-5 text-sm leading-7 text-muted-foreground">
                {service.description}
              </p>

              <ul className="mt-6 space-y-3">
                {service.features.map((feature) => (
                  <li key={feature} className="flex items-start gap-3 text-sm">
                    <span className="font-bold text-primary" aria-hidden="true">
                      ✓
                    </span>
                    <span>{feature}</span>
                  </li>
                ))}
              </ul>

              <Link
                href={service.href}
                className="mtns-cta mt-8 inline-flex w-fit items-center rounded-lg px-5 py-3 text-sm font-semibold"
              >
                {service.action} →
              </Link>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-16">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <SectionHeading
            title="Meet Our Mentors"
            description="Explore professionals already listed in the MTNS Academy consultant directory."
          />
          <Link
            href="/consultancy"
            className="text-sm font-semibold text-primary hover:underline"
          >
            View all consultants →
          </Link>
        </div>

        {result.items.length > 0 ? (
          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {result.items.map((profile) => (
              <article
                key={profile.slug}
                className="flex flex-col overflow-hidden rounded-2xl border border-border bg-card"
              >
                {profile.photo_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={profile.photo_url}
                    alt={profile.display_name}
                    className="h-56 w-full object-cover"
                  />
                ) : (
                  <div className="flex h-56 items-center justify-center bg-muted text-5xl font-bold text-muted-foreground">
                    {profile.display_name.charAt(0).toUpperCase()}
                  </div>
                )}

                <div className="flex flex-1 flex-col p-5">
                  <div className="flex flex-wrap gap-2">
                    {profile.is_featured && <Badge>Featured</Badge>}
                    <Badge>{profile.years_experience} years experience</Badge>
                  </div>
                  <h3 className="mt-3 text-lg font-bold">
                    {profile.display_name}
                  </h3>
                  <p className="mt-1 text-sm text-primary">
                    {profile.professional_title}
                  </p>
                  {profile.current_position && (
                    <p className="mt-2 text-sm text-muted-foreground">
                      {profile.current_position}
                    </p>
                  )}
                  <Link
                    href={`/consultancy/${encodeURIComponent(profile.slug)}`}
                    className="mtns-cta mt-5 inline-flex w-fit items-center rounded-lg px-4 py-2 text-sm font-semibold"
                  >
                    View Profile →
                  </Link>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <p className="mt-6 rounded-xl border border-border p-5 text-sm text-muted-foreground">
            Mentor profiles will appear here when published.
          </p>
        )}
      </section>

      <section className="mt-16 rounded-2xl border border-border bg-muted/40 p-7 text-center sm:p-10">
        <h2 className="text-2xl font-bold">Your next step starts here</h2>
        <p className="mx-auto mt-3 max-w-2xl text-sm leading-7 text-muted-foreground">
          Whether you need a focused counseling session or broader consultancy
          support, GuidanceHub connects you with the right service.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link
            href="/counseling"
            className="mtns-cta rounded-lg px-5 py-3 text-sm font-semibold"
          >
            Get Counseling
          </Link>
          <Link
            href="/consultancy"
            className="rounded-lg border border-border px-5 py-3 text-sm font-semibold hover:bg-background"
          >
            Find a Consultant
          </Link>
        </div>
      </section>

      <JsonLd data={breadcrumbSchema(TRAIL)} />
    </Container>
  );
}
