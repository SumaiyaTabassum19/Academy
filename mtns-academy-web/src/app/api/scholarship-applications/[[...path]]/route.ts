import { cookies } from 'next/headers';
import { NextRequest, NextResponse } from 'next/server';

import { API_BASE_URL } from '@/lib/config';

type RouteContext = {
  params: Promise<{ path?: string[] }>;
};

const ACCESS_COOKIE = 'mtns_access_token';
const REFRESH_COOKIE = 'mtns_refresh_token';

function cookieOptions() {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'lax' as const,
    path: '/',
  };
}

function saveTokens(response: NextResponse, accessToken: string, refreshToken: string) {
  const options = cookieOptions();
  response.cookies.set(ACCESS_COOKIE, accessToken, options);
  response.cookies.set(REFRESH_COOKIE, refreshToken, options);
}

function clearTokens(response: NextResponse) {
  response.cookies.delete(ACCESS_COOKIE);
  response.cookies.delete(REFRESH_COOKIE);
}

async function parseResponse(response: Response): Promise<unknown> {
  const text = await response.text();

  try {
    return text ? JSON.parse(text) : {};
  } catch {
    return { message: 'Invalid response from API server.' };
  }
}

async function refreshSession(refreshToken: string) {
  const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ refresh_token: refreshToken }),
    cache: 'no-store',
  });

  const body = await parseResponse(response) as {
    data?: { access_token?: string; refresh_token?: string };
  };

  if (
    !response.ok ||
    typeof body.data?.access_token !== 'string' ||
    typeof body.data?.refresh_token !== 'string'
  ) {
    return null;
  }

  return {
    accessToken: body.data.access_token,
    refreshToken: body.data.refresh_token,
  };
}

function getEndpoint(path: string[], method: 'GET' | 'POST') {
  const action = path.join('/');

  if (method === 'POST' && action === '') {
    return '/scholarship-applications';
  }

  if (method === 'GET' && action === 'me') {
    return '/scholarship-applications/me';
  }

  return null;
}

async function handle(
  request: NextRequest,
  context: RouteContext,
  method: 'GET' | 'POST',
) {
  const { path = [] } = await context.params;
  const endpoint = getEndpoint(path, method);

  if (!endpoint) {
    return NextResponse.json(
      { message: 'Scholarship application endpoint not found.' },
      { status: 404 },
    );
  }

  const cookieStore = await cookies();
  let accessToken = cookieStore.get(ACCESS_COOKIE)?.value;
  const refreshToken = cookieStore.get(REFRESH_COOKIE)?.value;

  if (!accessToken) {
    return NextResponse.json(
      { message: 'Please sign in to continue.' },
      { status: 401 },
    );
  }

  let body: string | undefined;

  if (method === 'POST') {
    try {
      const payload: unknown = await request.json();

      if (
        payload === null ||
        typeof payload !== 'object' ||
        Array.isArray(payload)
      ) {
        return NextResponse.json(
          { message: 'Invalid request body.' },
          { status: 400 },
        );
      }

      body = JSON.stringify(payload);
    } catch {
      return NextResponse.json(
        { message: 'A valid JSON request body is required.' },
        { status: 400 },
      );
    }
  }

  const send = (token: string) =>
    fetch(`${API_BASE_URL}${endpoint}`, {
      method,
      headers: {
        Accept: 'application/json',
        Authorization: `Bearer ${token}`,
        ...(method === 'POST' ? { 'Content-Type': 'application/json' } : {}),
      },
      ...(body !== undefined ? { body } : {}),
      cache: 'no-store',
    });

  try {
    let upstream = await send(accessToken);
    let refreshed: { accessToken: string; refreshToken: string } | null = null;

    if (upstream.status === 401 && refreshToken) {
      refreshed = await refreshSession(refreshToken);

      if (refreshed) {
        accessToken = refreshed.accessToken;
        upstream = await send(accessToken);
      }
    }

    const responseBody = await parseResponse(upstream);
    const response = NextResponse.json(responseBody, {
      status: upstream.status,
      headers: { 'Cache-Control': 'no-store' },
    });

    if (refreshed) {
      saveTokens(response, refreshed.accessToken, refreshed.refreshToken);
    } else if (upstream.status === 401) {
      clearTokens(response);
    }

    return response;
  } catch (error) {
    console.error('Scholarship application API error:', error);

    return NextResponse.json(
      { message: 'Unable to connect to the scholarship application service.' },
      { status: 503 },
    );
  }
}

export async function GET(request: NextRequest, context: RouteContext) {
  return handle(request, context, 'GET');
}

export async function POST(request: NextRequest, context: RouteContext) {
  return handle(request, context, 'POST');
}
