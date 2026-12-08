import type { Metadata } from 'next';
import ITServiceTrackingClient from './tracking-client';

export const metadata: Metadata = {
  title: 'Project Quotation & Payment',
  robots: { index: false, follow: false },
};

type Props = {
  searchParams: Promise<{ token?: string }>;
};

export default async function ITServiceTrackingPage({ searchParams }: Props) {
  const params = await searchParams;
  return <ITServiceTrackingClient token={params.token ?? ''} />;
}
