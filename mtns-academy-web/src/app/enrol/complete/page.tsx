import type { Metadata } from 'next';
import CompleteClient from './complete-client';

export const dynamic = 'force-dynamic';

export const metadata: Metadata = {
  title: 'Course Payment Completion',
  robots: { index: false, follow: false, nocache: true },
};

export default async function EnrolCompletePage({
  searchParams,
}: {
  searchParams: Promise<{
    order?: string;
    payment_result?: string;
  }>;
}) {
  const params = await searchParams;

  return (
    <CompleteClient
      orderUuid={params.order ?? ''}
      paymentResult={params.payment_result ?? ''}
    />
  );
}