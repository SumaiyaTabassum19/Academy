import { NextResponse } from 'next/server';

import { API_BASE_URL } from '@/lib/config';

export async function POST(request: Request) {
  try {
    const payload = await request.json();

    const response = await fetch(`${API_BASE_URL}/contact/messages`, {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
      cache: 'no-store',
    });

    const result = await response.json().catch(() => null);

    if (!response.ok) {
      return NextResponse.json(
        {
          message:
            typeof result?.detail === 'string'
              ? result.detail
              : 'Your message could not be sent. Please try again.',
        },
        { status: response.status },
      );
    }

    return NextResponse.json(result, { status: 200 });
  } catch {
    return NextResponse.json(
      { message: 'Unable to send your message right now. Please try again.' },
      { status: 503 },
    );
  }
}