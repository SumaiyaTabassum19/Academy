
import { cookies } from 'next/headers';
import { NextRequest, NextResponse } from 'next/server';

import { API_BASE_URL } from '@/lib/config';

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

type ApiBody = {
  data?: {
    access_token?: string;
    refresh_token?: string;
    two_factor_required?: boolean;
  };
  [key: string]: unknown;
};

const ACCESS_COOKIE = 'mtns_access_token';
const REFRESH_COOKIE = 'mtns_refresh_token';

const ALLOWED_PATHS = new Set([
  'register',
  'login',
  '2fa/verify',
  'activate/send-otp',
  'activate/verify',
  'login/otp/request',
  'login/otp/verify',
  'refresh',
  'logout',
  'profile',
]);

function cookieOptions() {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'lax' as const,
    path: '/',
  };
}

function clearSession(response: NextResponse) {
  response.cookies.delete(ACCESS_COOKIE);
  response.cookies.delete(REFRESH_COOKIE);
}

function saveSession(
  response: NextResponse,
  accessToken: string,
  refreshToken: string,
) {
  const options = cookieOptions();

  response.cookies.set(ACCESS_COOKIE, accessToken, options);
  response.cookies.set(REFRESH_COOKIE, refreshToken, options);
}

function removeTokens(body: ApiBody): ApiBody {
  if (!body.data || typeof body.data !== 'object') {
    return body;
  }

  const {
    access_token: _accessToken,
    refresh_token: _refreshToken,
    ...safeData
  } = body.data;

  return {
    ...body,
    data: safeData,
  };
}

export async function POST(
  request: NextRequest,
  context: RouteContext,
) {
  const { path } = await context.params;
  const action = path.join('/');

  if (!ALLOWED_PATHS.has(action)) {
    return NextResponse.json(
      { message: 'Authentication endpoint not found.' },
      { status: 404 },
    );
  }

  const cookieStore = await cookies();
  const accessToken = cookieStore.get(ACCESS_COOKIE)?.value;
  const refreshToken = cookieStore.get(REFRESH_COOKIE)?.value;

  let requestBody: Record<string, unknown> = {};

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

    requestBody = parsed as Record<string, unknown>;
  } catch {
    return NextResponse.json(
      { message: 'A valid JSON request body is required.' },
      { status: 400 },
    );
  }

  let backendPath = '';
  let backendBody = requestBody;
  const headers: Record<string, string> = {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  };

  switch (action) {
    case 'register':
      backendPath = '/users/register';
      break;

    case 'login':
      backendPath = '/auth/login';
      break;

    case '2fa/verify':
      backendPath = '/auth/2fa/verify';
      break;

    case 'activate/send-otp':
      backendPath = '/auth/activate/send-otp';

      if (!accessToken) {
        return NextResponse.json(
          { message: 'Please sign in before requesting activation OTP.' },
          { status: 401 },
        );
      }

      headers.Authorization = `Bearer ${accessToken}`;
      backendBody = {};
      break;

    case 'activate/verify':
      backendPath = '/auth/activate/verify';
      break;

    case 'login/otp/request':
      backendPath = '/auth/login/otp/request';
      break;

    case 'login/otp/verify':
      backendPath = '/auth/login/otp/verify';
      break;

    case 'refresh':
      backendPath = '/auth/refresh';

      if (!refreshToken) {
        return NextResponse.json(
          { message: 'Your session has expired. Please sign in again.' },
          { status: 401 },
        );
      }

      backendBody = { refresh_token: refreshToken };
      break;

    case 'logout':
      backendPath = '/auth/logout';

      if (!accessToken || !refreshToken) {
        const response = NextResponse.json(
          { message: 'You are already signed out.' },
          { status: 200 },
        );
        clearSession(response);
        return response;
      }

      headers.Authorization = `Bearer ${accessToken}`;
      backendBody = { refresh_token: refreshToken };
      break;
  }

  try {
    const backendResponse = await fetch(
      `${API_BASE_URL}${backendPath}`,
      {
        method: 'POST',
        headers,
        body: JSON.stringify(backendBody),
        cache: 'no-store',
      },
    );

    const responseText = await backendResponse.text();

    let responseBody: ApiBody;

    try {
      responseBody = JSON.parse(responseText) as ApiBody;
    } catch {
      responseBody = {
        message: 'The server returned an invalid response.',
      };
    }

    const data = responseBody.data;
    const hasTokens =
      typeof data?.access_token === 'string' &&
      typeof data?.refresh_token === 'string';

    const response = NextResponse.json(
      removeTokens(responseBody),
      { status: backendResponse.status },
    );

    if (backendResponse.ok && hasTokens) {
      saveSession(
        response,
        data.access_token!,
        data.refresh_token!,
      );
    }

    if (action === 'logout' && backendResponse.ok) {
      clearSession(response);
    }

    if (
      action === 'refresh' &&
      !backendResponse.ok
    ) {
      clearSession(response);
    }

    return response;
  } catch (error) {
    console.error('Authentication API error:', error);

    return NextResponse.json(
      { message: 'Unable to connect to the authentication server.' },
      { status: 503 },
    );
  }
}


export async function GET(
  _request: NextRequest,
  context: RouteContext,
) {
  const { path } = await context.params;
  const action = path.join('/');

  const backendPaths: Record<string, string> = {
    profile: '/auth/profile',
    'me/roles': '/auth/me/roles',
  };

  const backendPath = backendPaths[action];

  if (!backendPath) {
    return NextResponse.json(
      { message: 'Authentication endpoint not found.' },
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
    const backendResponse = await fetch(
      `${API_BASE_URL}${backendPath}`,
      {
        method: 'GET',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${accessToken}`,
        },
        cache: 'no-store',
      },
    );

    const responseText = await backendResponse.text();

    let responseBody: unknown;

    try {
      responseBody = JSON.parse(responseText);
    } catch {
      responseBody = {
        message: 'The server returned an invalid response.',
      };
    }

    return NextResponse.json(
      responseBody,
      { status: backendResponse.status },
    );
  } catch (error) {
    console.error(`Authentication GET API error (${action}):`, error);

    return NextResponse.json(
      { message: 'Unable to connect to the authentication server.' },
      { status: 503 },
    );
  }
}


export async function PUT(
  request: NextRequest,
  context: RouteContext,
) {
  const { path } = await context.params;

  if (path.join('/') !== '2fa') {
    return NextResponse.json(
      { message: 'Authentication endpoint not found.' },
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

  let body: unknown;

  try {
    body = await request.json();
  } catch {
    return NextResponse.json(
      { message: 'A valid JSON request body is required.' },
      { status: 400 },
    );
  }

  if (
    !body ||
    typeof body !== 'object' ||
    Array.isArray(body) ||
    typeof (body as { enabled?: unknown }).enabled !== 'boolean'
  ) {
    return NextResponse.json(
      { message: 'The enabled field must be a boolean.' },
      { status: 400 },
    );
  }

  try {
    const backendResponse = await fetch(`${API_BASE_URL}/auth/2fa`, {
      method: 'PUT',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify(body),
      cache: 'no-store',
    });

    const responseText = await backendResponse.text();
    let responseBody: unknown;

    try {
      responseBody = JSON.parse(responseText);
    } catch {
      responseBody = { message: 'The server returned an invalid response.' };
    }

    return NextResponse.json(responseBody, {
      status: backendResponse.status,
    });
  } catch (error) {
    console.error('Authentication 2FA PUT error:', error);

    return NextResponse.json(
      { message: 'Unable to connect to the authentication server.' },
      { status: 503 },
    );
  }
}

export async function PATCH(
  request: NextRequest,
  context: RouteContext,
) {
  const { path } = await context.params;

  if (path.join('/') !== 'profile') {
    return NextResponse.json(
      { message: 'Authentication endpoint not found.' },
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

  let body: unknown;

  try {
    body = await request.json();
  } catch {
    return NextResponse.json(
      { message: 'A valid JSON request body is required.' },
      { status: 400 },
    );
  }

  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return NextResponse.json(
      { message: 'Invalid request body.' },
      { status: 400 },
    );
  }

  try {
    const backendResponse = await fetch(`${API_BASE_URL}/auth/profile`, {
      method: 'PATCH',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify(body),
      cache: 'no-store',
    });

    const responseText = await backendResponse.text();
    let responseBody: unknown;

    try {
      responseBody = JSON.parse(responseText);
    } catch {
      responseBody = { message: 'The server returned an invalid response.' };
    }

    return NextResponse.json(responseBody, {
      status: backendResponse.status,
    });
  } catch (error) {
    console.error('Authentication profile PATCH error:', error);

    return NextResponse.json(
      { message: 'Unable to connect to the authentication server.' },
      { status: 503 },
    );
  }
}
