import type { Metadata } from 'next';

import { Button, Container } from '@/components/ui';
import GuestCheckoutForm from './guest-checkout-form';
import { getCourse } from '@/lib/api';

export const dynamic = 'force-dynamic';

export const metadata: Metadata = {
  title: 'Guest Course Checkout',
  robots: { index: false, follow: false, nocache: true },
};

export default async function EnrolPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const course = await getCourse(slug);

  if (!course) {
    return (
      <Container className="py-20">
        <div className="mx-auto max-w-lg rounded-[--radius-DEFAULT] border border-border bg-card p-8 text-center">
          <h1 className="text-2xl font-semibold">Course not found</h1>
          <p className="mt-3 text-muted-foreground">
            This course may no longer be available.
          </p>
          <div className="mt-6">
            <Button href="/courses" variant="outline">
              Browse courses
            </Button>
          </div>
        </div>
      </Container>
    );
  }

  return (
    <Container className="py-12 sm:py-20">
      <div className="mx-auto grid max-w-5xl gap-8 lg:grid-cols-[1fr_1.1fr]">
        <section className="rounded-[--radius-DEFAULT] border border-border bg-card p-6 sm:p-8">
          <p className="text-sm font-medium text-muted-foreground">
            MTNS Academy Course
          </p>
          <h1 className="mt-3 text-2xl font-semibold tracking-tight sm:text-3xl">
            Enrol in {course.name}
          </h1>
          {course.description && (
            <p className="mt-4 text-sm leading-7 text-muted-foreground">
              {course.description}
            </p>
          )}

          <div className="mt-6 border-t border-border pt-5">
            <h2 className="font-semibold">What happens next?</h2>
            <ol className="mt-3 space-y-3 text-sm text-muted-foreground">
              <li>1. Enter your name, email and mobile number.</li>
              <li>2. Complete payment through SSLCommerz.</li>
              <li>3. Create or access your student account.</li>
              <li>4. Verify your email and claim your course enrollment.</li>
            </ol>
          </div>

          <div className="mt-6">
            <Button href={`/courses/${course.slug}`} variant="outline">
              Back to course details
            </Button>
          </div>
        </section>

        <section className="rounded-[--radius-DEFAULT] border border-border bg-card p-6 sm:p-8">
          <GuestCheckoutForm
            courseSlug={course.slug}
            courseName={course.name}
            totalPrice={course.price?.total_price ?? null}
            currency={course.price?.currency ?? null}
          />
        </section>
      </div>
    </Container>
  );
}