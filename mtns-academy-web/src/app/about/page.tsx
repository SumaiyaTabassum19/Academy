import type { Metadata } from 'next';

import { JsonLd } from '@/components/jsonld';
import { Breadcrumbs, Button, Container, SectionHeading } from '@/components/ui';
import { SITE_NAME } from '@/lib/config';
import { breadcrumbSchema } from '@/lib/schema';

export const metadata: Metadata = {
  title: 'About',
  description: `What ${SITE_NAME} teaches, who teaches it, and how to reach us.`,
  alternates: { canonical: '/about' },
};

const TRAIL = [
  { name: 'Home', path: '/' },
  { name: 'About', path: '/about' },
];

export default function AboutPage() {
  return (
    <Container className="py-12">
      <Breadcrumbs trail={TRAIL} />

      <div className="mt-6 max-w-3xl">
        <SectionHeading title={`About ${SITE_NAME}`} />

        <div className="prose mt-8 max-w-none">
          <p>
            {SITE_NAME} runs two tracks. The academic track covers school and university syllabus subjects. The
            professional track covers the skills and test preparation that follow.
          </p>
          <p>
            Alongside both, counsellors work one-to-one with students on admissions strategy, subject choice, and
            study-abroad applications.
          </p>
          <h2>Getting in touch</h2>
          <p>
            Write to us and we will come back within one working day. For anything about a course you are enrolled
            in, message from your dashboard so we have the context.
          </p>
        </div>

        <div className="mt-8 flex flex-wrap gap-3">
          <Button href="/courses">Browse courses</Button>
          <Button href="/counseling" variant="outline">
            Book counselling
          </Button>
        </div>
      </div>

      <JsonLd data={breadcrumbSchema(TRAIL)} />
    </Container>
  );
}
