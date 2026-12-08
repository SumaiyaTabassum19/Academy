import type { Metadata } from 'next';
import RDServiceTrackingClient from './tracking-client';

export const metadata: Metadata = {
  title: 'Project Quotation & Payment',
  robots: { index: false, follow: false },
};

type Props = {
  searchParams: Promise<{ token?: string }>;
};

export default async function RDServiceTrackingPage({ searchParams }: Props) {
  const params = await searchParams;
  return <RDServiceTrackingClient token={params.token ?? ''} />;
}


