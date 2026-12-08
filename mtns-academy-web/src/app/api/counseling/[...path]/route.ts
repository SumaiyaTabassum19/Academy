import { cookies } from 'next/headers';
import { NextRequest, NextResponse } from 'next/server';

import { API_BASE_URL } from '@/lib/config';

type RouteContext = {
  params: Promise<{ path: string[] }>;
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

function saveTokens(
  response: NextResponse,
  accessToken: string,
  refreshToken: string,
) {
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
    data?: {
      access_token?: string;
      refresh_token?: string;
    };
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

function getEndpoint(path: string[], method: string, request: NextRequest) {
  const action = path.join('/');

  if (method === 'GET' && action === 'slots') {
    const params = new URLSearchParams();
    params.set('status', 'open');
    params.set('limit', '100');

    const offset = request.nextUrl.searchParams.get('offset');
    if (offset && /^\d+$/.test(offset)) {
      params.set('offset', offset);
    }

    return `/counseling/slots?${params.toString()}`;
  }

  if (method === 'GET' && action === 'bookings/me') {
    const params = new URLSearchParams();
    params.set('limit', '100');

    const offset = request.nextUrl.searchParams.get('offset');
    if (offset && /^\d+$/.test(offset)) {
      params.set('offset', offset);
    }

    return `/counseling/bookings/me?${params.toString()}`;
  }

  if (
    method === 'GET' &&
    path.length === 3 &&
    path[0] === 'bookings' &&
    path[1] === 'me' &&
    /^[0-9a-fA-F-]{36}$/.test(path[2])
  ) {
    return `/counseling/bookings/me/${encodeURIComponent(path[2])}`;
  }

  if (method === 'POST' && action === 'bookings') {
    return '/counseling/bookings';
  }

  if (method === 'POST' && action === 'payments') {
    return '/payments';
  }

  return null;
}

async function handle(
  request: NextRequest,
  context: RouteContext,
  method: 'GET' | 'POST',
) {
  const { path } = await context.params;
  const endpoint = getEndpoint(path, method, request);

  if (!endpoint) {
    return NextResponse.json(
      { message: 'Counselling endpoint not found.' },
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
      const parsed: unknown = await request.json();

      if (
        parsed === null ||
        typeof parsed !== 'object' ||
        Array.isArray(parsed)
      ) {
        return NextResponse.json(
          { message: 'Invalid request body.' },
          { status: 400 },
        );
      }

      body = JSON.stringify(parsed);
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
        ...(method === 'POST'
          ? { 'Content-Type': 'application/json' }
          : {}),
      },
      ...(body !== undefined ? { body } : {}),
      cache: 'no-store',
    });

  try {
    let backendResponse = await send(accessToken);
    let refreshed:
      | { accessToken: string; refreshToken: string }
      | null = null;

    if (backendResponse.status === 401 && refreshToken) {
      refreshed = await refreshSession(refreshToken);

      if (refreshed) {
        accessToken = refreshed.accessToken;
        backendResponse = await send(accessToken);
      }
    }

    const responseBody = await parseResponse(backendResponse);
    const response = NextResponse.json(
      responseBody,
      { status: backendResponse.status },
    );

    if (refreshed) {
      saveTokens(
        response,
        refreshed.accessToken,
        refreshed.refreshToken,
      );
    } else if (backendResponse.status === 401) {
      clearTokens(response);
    }

    return response;
  } catch (error) {
    console.error('Counselling API error:', error);

    return NextResponse.json(
      { message: 'Unable to connect to the counselling server.' },
      { status: 503 },
    );
  }
}

export async function GET(
  request: NextRequest,
  context: RouteContext,
) {
  return handle(request, context, 'GET');
}

export async function POST(
  request: NextRequest,
  context: RouteContext,
) {
  return handle(request, context, 'POST');
}
