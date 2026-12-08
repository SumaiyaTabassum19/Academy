import type { Metadata } from 'next';
import Link from 'next/link';

import { Badge, Breadcrumbs, Button, Container, SectionHeading } from '@/components/ui';

export const metadata: Metadata = {
  title: 'Solution Examples',
  description: 'Explore example project types MTNS Academy can discuss across business websites, education platforms and custom software.',
  alternates: { canonical: '/it-services/portfolio' }
};

const examples = [
  {
    type: 'Education Technology',
    title: 'Learning Management Platform',
    description: 'A platform concept for organizing courses, student enrollment, instructor activities and learning progress.',
    features: ['Course catalogue', 'Student and instructor roles', 'Learning progress', 'Administrative dashboard']
  },
  {
    type: 'Business Software',
    title: 'Business Management System',
    description: 'A configurable system concept for managing customers, internal workflows, records and operational reporting.',
    features: ['Role-based access', 'Customer records', 'Workflow management', 'Reports and dashboards']
  },
  {
    type: 'E-commerce',
    title: 'Online Storefront',
    description: 'An online shopping solution concept for product discovery, order handling and customer experience.',
    features: ['Product catalogue', 'Shopping cart', 'Order management', 'Payment integration planning']
  },
  {
    type: 'Corporate Web',
    title: 'Corporate Website',
    description: 'A professional online presence concept for presenting an organization, its services and contact information.',
    features: ['Responsive pages', 'Service information', 'Inquiry forms', 'Search-friendly structure']
  },
  {
    type: 'Custom API',
    title: 'Backend & API Platform',
    description: 'A backend solution concept that connects web applications to secure business logic and structured data.',
    features: ['REST API', 'Authentication', 'Database design', 'Integration endpoints']
  },
  {
    type: 'Product Design',
    title: 'Dashboard UI/UX',
    description: 'A user interface concept for making complex information and everyday tasks easier to understand.',
    features: ['User flows', 'Wireframes', 'Reusable components', 'Responsive interface']
  }
];

export default function ITPortfolioPage() {
  return (
    <>
      <section className="border-b border-border bg-muted/40">
        <Container className="py-12 sm:py-16">
          <Breadcrumbs trail={[
            { name: 'Home', path: '/' },
            { name: 'IT Services', path: '/it-services' },
            { name: 'Solution Examples', path: '/it-services/portfolio' }
          ]} />
          <div className="mt-9 max-w-3xl">
            <Badge>Project capabilities</Badge>
            <h1 className="mt-5 break-words text-3xl font-semibold tracking-tight sm:text-4xl lg:text-5xl">Solutions we can discuss and build.</h1>
            <p className="mt-5 text-lg leading-8 text-muted-foreground">
              Explore representative solution types across education, business software, e-commerce, web development and product design.
            </p>
          </div>
        </Container>
      </section>

      <Container className="py-14">
        <div className="mb-8 rounded-xl border border-border bg-muted/30 p-5 text-sm leading-7 text-muted-foreground">
          These are illustrative project concepts describing our service capabilities. They are not presented as completed client projects or verified case studies.
        </div>
        <SectionHeading title="Solution examples" description="Each project is scoped and planned according to the client's requirements." />
        <div className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {examples.map(example => (
            <article key={example.title} className="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-6">
              <Badge>{example.type}</Badge>
              <h2 className="mt-5 text-xl font-semibold">{example.title}</h2>
              <p className="mt-3 text-sm leading-7 text-muted-foreground">{example.description}</p>
              <ul className="mt-5 space-y-2">
                {example.features.map(feature => (
                  <li key={feature} className="flex gap-2 text-sm text-muted-foreground">
                    <span className="text-primary" aria-hidden="true">✓</span>{feature}
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
        <div className="mt-12 rounded-2xl bg-muted/50 p-4 sm:p-7 lg:p-10">
          <h2 className="text-2xl font-semibold">Have a different idea?</h2>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-muted-foreground">Tell us about the problem you want to solve. We can discuss a solution that fits your needs.</p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Button href="/it-services/request">Discuss a Project</Button>
            <Button href="/it-services" variant="outline">Browse Services</Button>
          </div>
        </div>
      </Container>
    </>
  );
}



