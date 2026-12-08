import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';

import { Button, Container } from '@/components/ui';
import { getRDServiceCatalogItem } from '@/lib/service-catalog';

type Props = {
  params: Promise<{ slug: string }>;
};

export const dynamic = 'force-dynamic';

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const service = await getRDServiceCatalogItem(slug);

  if (!service) {
    return { title: 'Research Service Not Found | MTNS Academy' };
  }

  return {
    title: `${service.title} | MTNS Academy R&D`,
    description: service.summary,
    alternates: {
      canonical: `/rd-services/${service.slug}`,
    },
  };
}

export default async function RDServiceDetailPage({ params }: Props) {
  const { slug } = await params;
  const service = await getRDServiceCatalogItem(slug);

  if (!service) {
    notFound();
  }

  const sections = [
    {
      number: '01',
      title: 'Who Is This Service For?',
      items: service.idealFor,
    },
    {
      number: '02',
      title: 'What Support Is Included?',
      items: service.deliverables,
    },
    {
      number: '03',
      title: 'Technologies & Methods',
      items: service.technologies,
    },
  ];

  return (
    <>
      <section className="border-b border-border bg-muted/40">
        <Container className="py-14 sm:py-20">
          <nav aria-label="Breadcrumb" className="mb-8 text-sm text-muted-foreground">
            <Link href="/" className="transition hover:text-primary">
              Home
            </Link>
            <span className="mx-2">/</span>
            <Link href="/rd-services" className="transition hover:text-primary">
              R&D Services
            </Link>
            <span className="mx-2">/</span>
            <span className="font-medium text-foreground">
              {service.shortTitle}
            </span>
          </nav>

          <div className="max-w-3xl">
            <span className="inline-flex rounded-full border border-primary/20 bg-primary/10 px-4 py-2 text-xs font-bold uppercase tracking-wider text-primary">
              {service.category}
            </span>

            <h1 className="mt-5 text-3xl font-bold tracking-tight sm:text-4xl lg:text-5xl">
              {service.title}
            </h1>

            <p className="mt-6 text-lg leading-8 text-muted-foreground">
              {service.summary}
            </p>
            {service.price ? <p className="mt-4 text-base font-semibold text-primary">Starting at ৳{service.price}</p> : null}
            {service.imageUrl ? <img src={service.imageUrl} alt={service.title} className="mt-7 max-h-[420px] w-full rounded-2xl object-cover" /> : null}

            <div className="mt-8 flex flex-wrap gap-3">
              <Button href={`/rd-services/request?service=${service.slug}`}>
                Request This Service
              </Button>
              <Button href="/rd-services" variant="outline">
                Explore All R&D Services
              </Button>
            </div>
          </div>
        </Container>
      </section>

      <Container className="py-12 sm:py-16">
        <div className="grid gap-10 lg:grid-cols-[1.5fr_1fr]">
          <div>
            <h2 className="text-2xl font-bold tracking-tight">
              About This Service
            </h2>
            <p className="mt-5 text-base leading-8 text-muted-foreground">
              {service.description}
            </p>

            <div className="mt-10 rounded-2xl border border-border bg-card p-6 sm:p-8">
              <h2 className="text-xl font-bold">
                How MTNS Can Support Your Research
              </h2>
              <p className="mt-3 text-sm leading-7 text-muted-foreground">
                Our approach is based on your research objectives, project
                requirements and agreed scope. Support is organized around
                clear deliverables, appropriate methods and responsible
                research practices.
              </p>

              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                {service.deliverables.map((item, index) => (
                  <div
                    key={item}
                    className="flex items-start gap-3 rounded-xl bg-muted/50 p-4"
                  >
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary">
                      {index + 1}
                    </span>
                    <span className="text-sm leading-6">{item}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <aside className="space-y-6">
            {sections.map(section => (
              <div
                key={section.number}
                className="rounded-2xl border border-border bg-card p-6"
              >
                <span className="text-sm font-bold text-primary">
                  {section.number}
                </span>
                <h2 className="mt-2 text-lg font-bold">
                  {section.title}
                </h2>
                <ul className="mt-4 space-y-3">
                  {section.items.map(item => (
                    <li
                      key={item}
                      className="flex items-start gap-2 text-sm leading-6 text-muted-foreground"
                    >
                      <span className="mt-0.5 text-primary" aria-hidden="true">
                        ✓
                      </span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </aside>
        </div>

        <section className="mt-14 rounded-2xl border border-primary/20 bg-primary/5 px-6 py-10 text-center sm:px-10">
          <h2 className="text-2xl font-bold tracking-tight">
            Ready to Discuss Your Project?
          </h2>
          <p className="mx-auto mt-3 max-w-2xl text-sm leading-7 text-muted-foreground">
            Share your research requirements with MTNS Academy and start
            with a clear project scope and consultation.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Button href={`/rd-services/request?service=${service.slug}`}>
              Submit a Research Request
            </Button>
            <Button href="/rd-services" variant="outline">
              Back to All Services
            </Button>
          </div>
        </section>
      </Container>
    </>
  );
}