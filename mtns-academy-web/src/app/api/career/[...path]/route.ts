import { NextRequest, NextResponse } from 'next/server';
import { API_BASE_URL } from '@/lib/config';

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

async function proxy(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  const parts = path ?? [];

  let upstreamPath: string | null = null;

  if (
    request.method === 'GET' &&
    parts.length >= 1 &&
    parts[0] === 'jobs' &&
    parts.length <= 2
  ) {
    const slug = parts[1];
    upstreamPath = slug
      ? `/public/careers/${encodeURIComponent(slug)}`
      : '/public/careers';
  } else if (
    request.method === 'POST' &&
    parts.length === 1 &&
    parts[0] === 'applications'
  ) {
    upstreamPath = '/career-applications';
  }

  if (!upstreamPath) {
    return NextResponse.json(
      { message: 'Career endpoint not found.' },
      { status: 404 },
    );
  }

  const target = new URL(`${API_BASE_URL}${upstreamPath}`);

  if (request.method === 'GET') {
    request.nextUrl.searchParams.forEach((value, key) => {
      target.searchParams.set(key, value);
    });
  }

  const headers = new Headers();
  const contentType = request.headers.get('content-type');

  if (contentType) headers.set('content-type', contentType);
  headers.set('accept', 'application/json');

  try {
    const upstream = await fetch(target, {
      method: request.method,
      headers,
      body: request.method === 'POST' ? await request.formData() : undefined,
      cache: 'no-store',
    });

    const responseBody = await upstream.text();

    return new NextResponse(responseBody, {
      status: upstream.status,
      headers: {
        'content-type':
          upstream.headers.get('content-type') ?? 'application/json',
        'cache-control': 'no-store',
      },
    });
  } catch {
    return NextResponse.json(
      { message: 'Career service is temporarily unavailable.' },
      { status: 502 },
    );
  }
}

export async function GET(request: NextRequest, context: RouteContext) {
  return proxy(request, context);
}

export async function POST(request: NextRequest, context: RouteContext) {
  return proxy(request, context);
}