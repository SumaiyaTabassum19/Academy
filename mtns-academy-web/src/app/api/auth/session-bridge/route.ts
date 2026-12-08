import { NextRequest, NextResponse } from 'next/server';
import { API_BASE_URL } from '@/lib/config';

export const dynamic = 'force-dynamic';

const ACCESS_COOKIE = 'mtns_access_token';
const REFRESH_COOKIE = 'mtns_refresh_token';

const cookieOptions = {
  httpOnly: true,
  secure: process.env.NODE_ENV === 'production',
  sameSite: 'lax' as const,
  path: '/',
};

function allowedDashboardOrigin(): string {
  const configured = process.env.DASHBOARD_URL ?? 'http://localhost:5173';
  return new URL(configured).origin;
}

function corsHeaders(origin: string) {
  return {
    'Access-Control-Allow-Origin': origin,
    'Access-Control-Allow-Credentials': 'true',
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Vary': 'Origin',
    'Cache-Control': 'no-store',
  };
}

function jsonResponse(
  body: unknown,
  status: number,
  origin: string,
) {
  return NextResponse.json(body, {
    status,
    headers: corsHeaders(origin),
  });
}

function clearSession(response: NextResponse) {
  response.cookies.set(ACCESS_COOKIE, '', {
    ...cookieOptions,
    maxAge: 0,
  });

  response.cookies.set(REFRESH_COOKIE, '', {
    ...cookieOptions,
    maxAge: 0,
  });
}

export async function OPTIONS(request: NextRequest) {
  const origin = request.headers.get('origin');

  if (!origin || origin !== allowedDashboardOrigin()) {
    return new NextResponse(null, { status: 403 });
  }

  return new NextResponse(null, {
    status: 204,
    headers: corsHeaders(origin),
  });
}

export async function POST(request: NextRequest) {
  const origin = request.headers.get('origin');

  if (!origin || origin !== allowedDashboardOrigin()) {
    return NextResponse.json(
      { detail: 'Origin not allowed.' },
      { status: 403 },
    );
  }

  let body: {
    action?: string;
    access_token?: string;
    refresh_token?: string;
  };

  try {
    body = await request.json();
  } catch {
    return jsonResponse(
      { detail: 'Invalid JSON request body.' },
      400,
      origin,
    );
  }

  if (body.action === 'logout') {
    const response = jsonResponse({ ok: true }, 200, origin);
    clearSession(response);
    return response;
  }

  const accessToken = body.access_token;
  const refreshToken = body.refresh_token;

  if (
    typeof accessToken !== 'string' ||
    !accessToken ||
    typeof refreshToken !== 'string' ||
    !refreshToken
  ) {
    return jsonResponse(
      { detail: 'Valid session tokens are required.' },
      400,
      origin,
    );
  }

  try {
    // Never trust tokens supplied by the browser without backend validation.
    const verification = await fetch(
      `${API_BASE_URL}/auth/profile`,
      {
        method: 'GET',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${accessToken}`,
        },
        cache: 'no-store',
      },
    );

    if (!verification.ok) {
      return jsonResponse(
        { detail: 'Dashboard session could not be verified.' },
        verification.status === 401 ? 401 : 502,
        origin,
      );
    }

    const response = jsonResponse({ ok: true }, 200, origin);

    response.cookies.set(
      ACCESS_COOKIE,
      accessToken,
      cookieOptions,
    );

    response.cookies.set(
      REFRESH_COOKIE,
      refreshToken,
      cookieOptions,
    );

    return response;
  } catch {
    return jsonResponse(
      { detail: 'Unable to verify dashboard session.' },
      503,
      origin,
    );
  }
}