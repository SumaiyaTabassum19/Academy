import { NextRequest, NextResponse } from 'next/server';
import { API_BASE_URL } from '@/lib/config';

export async function POST(request: NextRequest) {
  let payload: unknown;

  try {
    payload = await request.json();
  } catch {
    return NextResponse.json(
      { detail: 'Invalid JSON request body.' },
      { status: 400 },
    );
  }

  try {
    const upstream = await fetch(API_BASE_URL + '/course-questions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      cache: 'no-store',
    });

    const responseBody = await upstream.json().catch(() => ({
      detail: 'Unable to process the request.',
    }));

    return NextResponse.json(responseBody, {
      status: upstream.status,
      headers: { 'Cache-Control': 'no-store' },
    });
  } catch {
    return NextResponse.json(
      { detail: 'The question service is currently unavailable.' },
      { status: 502 },
    );
  }
}
