import { NextRequest, NextResponse } from 'next/server';
import { API_BASE_URL } from '@/lib/config';

type Context = {
  params: Promise<{ orderUuid: string }>;
};

export async function POST(_request: NextRequest, context: Context) {
  try {
    const { orderUuid } = await context.params;

    const response = await fetch(
      `${API_BASE_URL}/public/guest-course-orders/${encodeURIComponent(orderUuid)}/checkout`,
      {
        method: 'POST',
        headers: { Accept: 'application/json' },
        cache: 'no-store',
      },
    );

    const result = await response.json().catch(() => ({
      message: 'Invalid response from payment service.',
    }));

    return NextResponse.json(result, { status: response.status });
  } catch {
    return NextResponse.json(
      { message: 'Unable to start secure checkout.' },
      { status: 503 },
    );
  }
}