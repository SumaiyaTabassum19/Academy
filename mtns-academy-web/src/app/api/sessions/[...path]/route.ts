import { cookies } from 'next/headers';
import { NextRequest, NextResponse } from 'next/server';

import { API_BASE_URL } from '@/lib/config';

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

const ACCESS_COOKIE = 'mtns_access_token';

async function proxy(
  method: 'GET' | 'POST' | 'DELETE',
  request: NextRequest,
  context: RouteContext,
) {
  const { path } = await context.params;
  const action = path.join('/');
  let backendPath = '';

  if (method === 'GET' && action === 'me') {
    backendPath = '/sessions/me';
  } else if (method === 'POST' && action === 'me/revoke-others') {
    backendPath = '/sessions/me/revoke-others';
  } else if (
    method === 'DELETE' &&
    path.length === 2 &&
    path[0] === 'me' &&
    /^[0-9a-f-]{36}$/i.test(path[1])
  ) {
    backendPath = `/sessions/me/${encodeURIComponent(path[1])}`;
  } else {
    return NextResponse.json(
      { message: 'Session endpoint not found.' },
      { status: 404 },
    );
  }

  const cookieStore = await cookies();
  const accessToken = cookieStore.get(ACCESS_COOKIE)?.value;

  if (!accessToken) {
    return NextResponse.json(
      { message: 'Please sign in to continue.' },
      { status: 401 },
    );
  }

  try {
    const headers: Record<string, string> = {
      Accept: 'application/json',
      Authorization: `Bearer ${accessToken}`,
    };

    const options: RequestInit = {
      method,
      headers,
      cache: 'no-store',
    };

    if (method === 'POST') {
      headers['Content-Type'] = 'application/json';
      options.body = '{}';
    }

    const backendResponse = await fetch(
      `${API_BASE_URL}${backendPath}`,
      options,
    );

    const responseText = await backendResponse.text();
    let responseBody: unknown;

    try {
      responseBody = responseText ? JSON.parse(responseText) : {};
    } catch {
      responseBody = {
        message: 'The server returned an invalid response.',
      };
    }

    return NextResponse.json(responseBody, {
      status: backendResponse.status,
    });
  } catch (error) {
    console.error(`Session API ${method} error:`, error);

    return NextResponse.json(
      { message: 'Unable to connect to the session server.' },
      { status: 503 },
    );
  }
}

export async function GET(request: NextRequest, context: RouteContext) {
  return proxy('GET', request, context);
}

export async function POST(request: NextRequest, context: RouteContext) {
  return proxy('POST', request, context);
}

export async function DELETE(request: NextRequest, context: RouteContext) {
  return proxy('DELETE', request, context);
}