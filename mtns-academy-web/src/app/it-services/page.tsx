import type { Metadata } from 'next';
import Link from 'next/link';
import Image from 'next/image';

import { Badge, Breadcrumbs, Button, Container, SectionHeading } from '@/components/ui';
import { projectProcess } from '@/lib/it-services';
import { getITServiceCatalog } from '@/lib/service-catalog';
import { absoluteUrl, SITE_NAME } from '@/lib/config';

export const metadata: Metadata = {
  title: 'IT Services',
  description: 'Explore website development, custom software, web applications, UI/UX design, backend APIs and IT support from MTNS Academy.',
  alternates: { canonical: '/it-services' },
  openGraph: {
    title: `IT Services | ${SITE_NAME}`,
    description: 'Technology solutions for businesses, education providers and professionals.'
  }
};

const faqs = [
  {
    question: 'Who can request an IT service?',
    answer: 'Businesses, educational institutions, startups, professionals and organizations can contact us to discuss a project.'
  },
  {
    question: 'How much does a project cost?',
    answer: 'Pricing depends on the project scope, features, integrations, timeline and support requirements. We discuss these details before preparing a quotation.'
  },
  {
    question: 'Can you improve an existing website or application?',
    answer: 'Yes. Existing projects can be assessed for bug fixes, improvements, redesign, performance and maintenance, subject to a technical review.'
  },
  {
    question: 'Do you provide ongoing support?',
    answer: 'Maintenance and support can be discussed as part of the project scope or as a separate arrangement.'
  },
  {
    question: 'How do I get started?',
    answer: 'Review the services and prepare a project request. Our team can then discuss the requirements and possible next steps.'
  }
];

export default async function ITServicesPage() {
  const itServices = await getITServiceCatalog();

  return (
    <>
      <section className="relative isolate overflow-hidden border-b border-border bg-background">
        <Container className="py-7 sm:py-9 lg:py-10">
          <Breadcrumbs trail={[{ name: 'Home', path: '/' }, { name: 'IT Services', path: '/it-services' }]} />

          <div className="mt-7 grid items-center gap-9 lg:grid-cols-[1fr_0.95fr] lg:gap-12">
            <div className="min-w-0">
              <Badge>MTNS Academy | Technology Solutions</Badge>

              <h1 className="mt-5 max-w-2xl break-words text-3xl font-bold leading-tight tracking-tight text-heading sm:text-4xl lg:text-5xl">
                Technology solutions built around your goals.
              </h1>

              <p className="mt-5 max-w-xl text-base leading-8 text-muted-foreground sm:text-lg">
                From professional websites to custom software and technical support, explore practical digital solutions designed to help your organization move forward.
              </p>

              <div className="mt-7 flex flex-wrap gap-3">
                <Link
                  href="/it-services/request"
                  className="mtns-cta inline-flex min-h-12 items-center justify-center rounded-lg px-6 py-3 text-sm font-bold"
                >
                  Start a Project
                  <span className="ml-2" aria-hidden="true">&rarr;</span>
                </Link>

                <Link
                  href="/it-services/portfolio"
                  className="inline-flex min-h-12 items-center justify-center rounded-lg border border-border bg-card px-6 py-3 text-sm font-semibold text-foreground transition-colors hover:border-primary hover:text-primary"
                >
                  Explore Our Work
                </Link>
              </div>

              <div className="mt-8 flex flex-wrap gap-x-6 gap-y-3 text-sm font-medium text-muted-foreground">
                <span>Web & Software Development</span>
                <span>UI/UX & Digital Experiences</span>
                <span>Technical Support</span>
              </div>
            </div>

            <div className="relative min-h-[260px] overflow-hidden rounded-2xl border border-border bg-muted shadow-xl sm:min-h-[340px] lg:min-h-[420px]">
              <Image
                src="/images/IT-Service.jpg"
                alt="IT services and technology solutions by MTNS Academy"
                fill
                priority
                quality={90}
                sizes="(max-width: 1024px) 100vw, 50vw"
                className="object-cover object-center"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-950/45 via-transparent to-transparent" />
              <div className="absolute bottom-5 left-5 right-5 rounded-xl border border-white/20 bg-slate-950/55 p-4 text-white backdrop-blur-md sm:bottom-6 sm:left-6 sm:right-6">
                <p className="text-xs font-bold tracking-[0.16em] text-white/75">
                  IDEAS INTO INNOVATION
                </p>
                <p className="mt-1 text-lg font-semibold sm:text-xl">
                  Build smarter. Grow further.
                </p>
              </div>
            </div>
          </div>

          <div className="mt-9 grid gap-3 sm:grid-cols-3">
            {[
              ['Web & Digital', 'Websites, e-commerce and digital experiences'],
              ['Software & Systems', 'Applications, APIs and education technology'],
              ['Design & Support', 'UI/UX, branding and technical operations']
            ].map(([title, description]) => (
              <div key={title} className="rounded-2xl border border-border bg-card p-5 shadow-sm transition-all duration-300 hover:border-primary/40 hover:shadow-md transition-all duration-300 hover:-translate-y-1 hover:border-primary/50 hover:shadow-md">
                <h2 className="font-semibold text-heading">{title}</h2>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">{description}</p>
              </div>
            ))}
          </div>
        </Container>
      </section>

      <Container className="py-16">
        <SectionHeading
          title="Our IT services"
          description="Choose a service to explore its scope, potential deliverables and the types of projects it can support."
        />
        <div className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {itServices.map((service, index) => (
            <article key={service.slug} className="flex h-full min-w-0 flex-col rounded-2xl border border-border bg-card p-5 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-primary/50 hover:shadow-lg sm:p-6">
              {service.imageUrl ? (
                <img src={service.imageUrl} alt={service.title} className="mb-5 h-44 w-full rounded-xl object-cover" />
              ) : null}              <div className="flex items-center justify-between gap-3">
                <Badge>{service.category}</Badge>
                <span className="text-sm font-medium text-muted-foreground">{String(index + 1).padStart(2, '0')}</span>
              </div>
              <h2 className="mt-5 text-xl font-semibold">{service.title}</h2>
              <p className="mt-3 flex-1 text-sm leading-7 text-muted-foreground">{service.summary}</p>
              {service.price ? <p className="mt-3 text-sm font-semibold text-primary">Starting at ৳{service.price}</p> : null}              <Link href={`/it-services/${service.slug}`} className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-primary hover:underline">
                Explore service <span aria-hidden="true">→</span>
              </Link>
            </article>
          ))}
        </div>
      </Container>

      <section className="border-y border-border bg-muted/30">
        <Container className="py-16">
          <SectionHeading
            title="How we work"
            description="A clear process helps both sides understand the scope and expectations before delivery."
          />
          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {projectProcess.map(item => (
              <div key={item.step} className="rounded-2xl border border-border bg-card p-5 shadow-sm transition-all duration-300 hover:border-primary/40 hover:shadow-md">
                <p className="text-sm font-semibold text-primary">{item.step}</p>
                <h3 className="mt-3 font-semibold">{item.title}</h3>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">{item.description}</p>
              </div>
            ))}
          </div>
        </Container>
      </section>

      <Container className="py-16">
        <SectionHeading title="Frequently asked questions" description="A few things to know before starting a project." />
        <div className="mt-7 divide-y divide-border border-y border-border">
          {faqs.map(item => (
            <details key={item.question} className="group py-5">
              <summary className="cursor-pointer list-none font-medium marker:hidden">
                <span className="flex items-center justify-between gap-4">
                  {item.question}
                  <span className="text-primary transition-transform group-open:rotate-45" aria-hidden="true">+</span>
                </span>
              </summary>
              <p className="mt-3 max-w-3xl text-sm leading-7 text-muted-foreground">{item.answer}</p>
            </details>
          ))}
        </div>
      </Container>

      <section className="pb-16">
        <Container>
          <div className="rounded-2xl bg-primary px-4 py-8 text-primary-foreground sm:px-10 sm:py-12">
            <h2 className="max-w-2xl text-2xl font-semibold sm:text-3xl">Have a project in mind?</h2>
            <p className="mt-3 max-w-2xl text-sm leading-7 opacity-90">
              Tell us what you are trying to build or improve. We can discuss the requirements and possible next steps.
            </p>
            <div className="mt-6">
              <Link href="/it-services/request" className="mtns-service-cta mtns-cta inline-flex rounded-[--radius-DEFAULT] px-5 py-3 text-sm font-semibold">
                Start a project discussion
              </Link>
            </div>
          </div>
        </Container>
      </section>
    </>
  );
}



