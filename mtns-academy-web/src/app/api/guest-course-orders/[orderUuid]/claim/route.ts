import { cookies } from 'next/headers';
import { NextRequest, NextResponse } from 'next/server';
import { API_BASE_URL } from '@/lib/config';

type Context = {
  params: Promise<{ orderUuid: string }>;
};

export async function POST(_request: NextRequest, context: Context) {
  const cookieStore = await cookies();
  const accessToken = cookieStore.get('mtns_access_token')?.value;

  if (!accessToken) {
    return NextResponse.json(
      { message: 'Please verify or sign in to your student account first.' },
      { status: 401 },
    );
  }

  try {
    const { orderUuid } = await context.params;

    const response = await fetch(
      `${API_BASE_URL}/public/guest-course-orders/${encodeURIComponent(orderUuid)}/claim`,
      {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${accessToken}`,
        },
        cache: 'no-store',
      },
    );

    const result = await response.json().catch(() => ({
      message: 'Invalid response from enrollment service.',
    }));

    return NextResponse.json(result, { status: response.status });
  } catch {
    return NextResponse.json(
      { message: 'Unable to claim the paid course order.' },
      { status: 503 },
    );
  }
}