import { NextRequest, NextResponse } from 'next/server';
import { API_BASE_URL } from '@/lib/config';

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const idempotencyKey = request.headers.get('Idempotency-Key');

    if (!idempotencyKey) {
      return NextResponse.json(
        { message: 'Missing checkout request key.' },
        { status: 400 },
      );
    }

    const response = await fetch(
      `${API_BASE_URL}/public/guest-course-orders`,
      {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
          'Idempotency-Key': idempotencyKey,
        },
        body: JSON.stringify(body),
        cache: 'no-store',
      },
    );

    const result = await response.json().catch(() => ({
      message: 'Invalid response from checkout service.',
    }));

    return NextResponse.json(result, { status: response.status });
  } catch {
    return NextResponse.json(
      { message: 'Unable to create the course order.' },
      { status: 503 },
    );
  }
}