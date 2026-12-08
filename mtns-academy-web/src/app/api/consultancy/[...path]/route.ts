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

async function proxyRequest(
  request: NextRequest,
  backendPath: string,
  method: 'GET' | 'POST',
  bodyType: 'none' | 'json' | 'form',
) {
  const cookieStore = await cookies();
  let accessToken = cookieStore.get(ACCESS_COOKIE)?.value;
  const refreshToken = cookieStore.get(REFRESH_COOKIE)?.value;

  if (!accessToken) {
    return NextResponse.json(
      { message: 'Please sign in to continue.' },
      { status: 401 },
    );
  }

  let body: FormData | string | undefined;

  try {
    if (bodyType === 'form') {
      body = await request.formData();
    } else if (bodyType === 'json') {
      body = await request.text();
      if (!body) body = '{}';
    }
  } catch {
    return NextResponse.json(
      { message: 'A valid request body is required.' },
      { status: 400 },
    );
  }

  const send = (token: string) =>
    fetch(`${API_BASE_URL}${backendPath}`, {
      method,
      headers: {
        Accept: 'application/json',
        Authorization: `Bearer ${token}`,
        ...(bodyType === 'json'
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
      saveTokens(response, refreshed.accessToken, refreshed.refreshToken);
    } else if (backendResponse.status === 401) {
      clearTokens(response);
    }

    return response;
  } catch (error) {
    console.error('Consultancy API proxy error:', error);

    return NextResponse.json(
      { message: 'Unable to connect to the Consultancy server.' },
      { status: 503 },
    );
  }
}

export async function GET(
  request: NextRequest,
  context: RouteContext,
) {
  const { path } = await context.params;

  if (path.join('/') !== 'requests/me') {
    return NextResponse.json(
      { message: 'Consultancy endpoint not found.' },
      { status: 404 },
    );
  }

  const query = request.nextUrl.search;
  return proxyRequest(
    request,
    `/consultancy/requests/me${query}`,
    'GET',
    'none',
  );
}

export async function POST(
  request: NextRequest,
  context: RouteContext,
) {
  const { path } = await context.params;
  const endpoint = path.join('/');

  if (endpoint === 'requests/apply') {
    return proxyRequest(
      request,
      '/consultancy/requests/apply',
      'POST',
      'form',
    );
  }

  if (endpoint === 'payments/initiate') {
    return proxyRequest(
      request,
      '/payments',
      'POST',
      'json',
    );
  }

  return NextResponse.json(
    { message: 'Consultancy endpoint not found.' },
    { status: 404 },
  );
}
