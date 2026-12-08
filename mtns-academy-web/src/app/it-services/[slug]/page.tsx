import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';

import { Badge, Breadcrumbs, Button, Container, SectionHeading } from '@/components/ui';
import { getITServiceCatalog, getITServiceCatalogItem } from '@/lib/service-catalog';

type Props = {
  params: Promise<{ slug: string }>;
};

export const dynamic = 'force-dynamic';

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const service = await getITServiceCatalogItem(slug);

  if (!service) {
    return { title: 'Service Not Found' };
  }

  return {
    title: service.title,
    description: service.summary,
    alternates: { canonical: `/it-services/${service.slug}` },
    openGraph: {
      title: `${service.title} | MTNS Academy`,
      description: service.summary,
    },
  };
}

export default async function ITServiceDetailPage({ params }: Props) {
  const { slug } = await params;
  const service = await getITServiceCatalogItem(slug);

  if (!service) notFound();

  const itServices = await getITServiceCatalog();
  const relatedServices = itServices
    .filter(item => item.slug !== service.slug && item.category === service.category)
    .concat(itServices.filter(item => item.slug !== service.slug && item.category !== service.category))
    .slice(0, 3);

  return (
    <>
      <section className="border-b border-border bg-muted/40">
        <Container className="py-12 sm:py-16">
          <Breadcrumbs trail={[
            { name: 'Home', path: '/' },
            { name: 'IT Services', path: '/it-services' },
            { name: service.title, path: `/it-services/${service.slug}` },
          ]} />

          <div className="mt-9 max-w-3xl">
            <Badge>{service.category}</Badge>
            <h1 className="mt-5 text-4xl font-semibold tracking-tight sm:text-5xl">
              {service.title}
            </h1>
            <p className="mt-5 text-lg leading-8 text-muted-foreground">
              {service.summary}
            </p>
            {service.price ? <p className="mt-4 text-base font-semibold text-primary">Starting at ৳{service.price}</p> : null}
            {service.imageUrl ? <img src={service.imageUrl} alt={service.title} className="mt-7 max-h-[420px] w-full rounded-2xl object-cover" /> : null}
            <div className="mt-8 flex flex-wrap gap-3">
              <Button href={`/it-services/request?service=${service.slug}`}>
                Discuss This Service
              </Button>
              <Button href="/it-services" variant="outline">
                All IT Services
              </Button>
            </div>
          </div>
        </Container>
      </section>

      <Container className="py-14 sm:py-16">
        <div className="grid gap-10 lg:grid-cols-[1.2fr_0.8fr]">
          <div>
            <SectionHeading title="About this service" />
            <p className="mt-5 leading-8 text-muted-foreground">
              {service.description}
            </p>

            <h2 className="mt-10 text-2xl font-semibold">Who can benefit?</h2>
            <ul className="mt-5 grid gap-3 sm:grid-cols-2">
              {service.idealFor.map(item => (
                <li key={item} className="rounded-lg border border-border bg-card p-4 text-sm leading-6">
                  <span className="mr-2 text-primary" aria-hidden="true">✓</span>
                  {item}
                </li>
              ))}
            </ul>
          </div>

          <aside className="h-fit rounded-xl border border-border bg-card p-6">
            <h2 className="text-xl font-semibold">Potential deliverables</h2>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              Final deliverables are agreed after reviewing your requirements and project scope.
            </p>
            <ul className="mt-5 space-y-3">
              {service.deliverables.map(item => (
                <li key={item} className="flex gap-2 text-sm leading-6">
                  <span className="text-primary" aria-hidden="true">✓</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </aside>
        </div>

        <section className="mt-14 rounded-xl border border-border bg-muted/30 p-6 sm:p-8">
          <h2 className="text-2xl font-semibold">Technologies and tools</h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            Tools are selected according to the project requirements and agreed technical scope.
          </p>
          <div className="mt-5 flex flex-wrap gap-2">
            {service.technologies.map(technology => (
              <span key={technology} className="rounded-full border border-border bg-card px-3 py-1.5 text-sm">
                {technology}
              </span>
            ))}
          </div>
        </section>

        <section className="mt-14">
          <SectionHeading
            title="Explore related services"
            description="Other areas that may complement your project."
          />
          <div className="mt-6 grid gap-4 md:grid-cols-3">
            {relatedServices.map(item => (
              <article key={item.slug} className="rounded-xl border border-border bg-card p-5">
                <Badge>{item.category}</Badge>
                <h3 className="mt-4 font-semibold">{item.title}</h3>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">{item.summary}</p>
                <Link
                  href={`/it-services/${item.slug}`}
                  className="mt-4 inline-flex text-sm font-semibold text-primary hover:underline"
                >
                  Explore service →
                </Link>
              </article>
            ))}
          </div>
        </section>

        <section className="mt-14 rounded-2xl bg-primary px-6 py-9 text-primary-foreground sm:px-10">
          <h2 className="text-2xl font-semibold">Let's discuss your requirements.</h2>
          <p className="mt-3 max-w-2xl text-sm leading-7 opacity-90">
            Share your goals and expected features. The project scope, timeline and quotation can be discussed before work begins.
          </p>
          <div className="mt-6">
            <Link
              href={`/it-services/request?service=${service.slug}`}
              className="mtns-service-cta mtns-cta inline-flex rounded-[--radius-DEFAULT] px-5 py-3 text-sm font-semibold"
            >
              Discuss This Project
            </Link>
          </div>
        </section>
      </Container>
    </>
  );
}