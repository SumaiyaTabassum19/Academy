import type { Metadata } from 'next';
import { Badge, Breadcrumbs, Container } from '@/components/ui';
import { getITServiceCatalog } from '@/lib/service-catalog';
import ITServiceRequestForm from './request-form';

export const metadata: Metadata = {
  title: 'Discuss an IT Project',
  description: 'Prepare your project requirements for a consultation with MTNS Academy.',
  alternates: { canonical: '/it-services/request' }
};

type Props = { searchParams: Promise<{ service?: string }> };

export default async function ITServiceRequestPage({ searchParams }: Props) {
  const params = await searchParams;
  const itServices = await getITServiceCatalog();
  const selectedService = itServices.find(item => item.slug === params.service);

  return (
    <Container className="py-10 sm:py-14">
      <Breadcrumbs trail={[
        { name: 'Home', path: '/' },
        { name: 'IT Services', path: '/it-services' },
        { name: 'Project Discussion', path: '/it-services/request' }
      ]} />

      <div className="mt-9 grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
        <div>
          <Badge>Project consultation</Badge>
          <h1 className="mt-5 text-4xl font-semibold tracking-tight">Tell us about your project.</h1>
          <p className="mt-5 leading-8 text-muted-foreground">
            A clear project brief helps us understand what you need, identify the right service and discuss a realistic scope.
          </p>
          <div className="mt-8 rounded-xl border border-border bg-muted/30 p-5">
            <h2 className="font-semibold">What happens next?</h2>
            <ol className="mt-4 space-y-3 text-sm leading-6 text-muted-foreground">
              <li>1. Share your project requirements.</li>
              <li>2. The MTNS team reviews the scope.</li>
              <li>3. Discuss features, timeline and budget.</li>
              <li>4. Agree on the project plan before work begins.</li>
            </ol>
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-6 sm:p-8">
          <h2 className="text-xl font-semibold">Project request form</h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            Tell us about your requirements. Our team will review your request and contact you to discuss the project scope.
          </p>
          <ITServiceRequestForm
            services={itServices.map(({ slug, title }) => ({ slug, title }))}
            selectedService={selectedService?.slug ?? ''}
          />
        </div>
      </div>
    </Container>
  );
}
