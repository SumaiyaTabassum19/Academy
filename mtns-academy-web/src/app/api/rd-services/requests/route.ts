import { NextResponse } from 'next/server';
import { cookies } from 'next/headers';
import { RD_API_BASE_URL } from '@/lib/rd-services-api';

export const dynamic = 'force-dynamic';

const ACCESS_COOKIE = 'mtns_access_token';
const REFRESH_COOKIE = 'mtns_refresh_token';

const cookieOptions = {
  httpOnly: true,
  secure: process.env.NODE_ENV === 'production',
  sameSite: 'lax' as const,
  path: '/',
};

async function refreshSession(refreshToken: string) {
  try {
    const response = await fetch(`${RD_API_BASE_URL}/auth/refresh`, {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: 'no-store',
    });

    if (!response.ok) return null;

    const result = await response.json().catch(() => null);
    const data = result?.data;

    if (
      typeof data?.access_token !== 'string' ||
      typeof data?.refresh_token !== 'string'
    ) {
      return null;
    }

    return {
      accessToken: data.access_token as string,
      refreshToken: data.refresh_token as string,
    };
  } catch {
    return null;
  }
}

export async function GET(request: Request) {
  try {
    const cookieStore = await cookies();
    let accessToken = cookieStore.get(ACCESS_COOKIE)?.value;
    const refreshToken = cookieStore.get(REFRESH_COOKIE)?.value;

    let refreshed: Awaited<ReturnType<typeof refreshSession>> = null;

    if (!accessToken && refreshToken) {
      refreshed = await refreshSession(refreshToken);
      accessToken = refreshed?.accessToken;
    }

    if (!accessToken) {
      return NextResponse.json(
        { detail: 'Your session has expired. Please sign in again.' },
        { status: 401 },
      );
    }

    const query = new URL(request.url).search;

    const loadRequests = (token: string) =>
      fetch(`${RD_API_BASE_URL}/rd-services/requests${query}`, {
        method: 'GET',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${token}`,
        },
        cache: 'no-store',
      });

    let response = await loadRequests(accessToken);

    if (response.status === 401 && refreshToken) {
      refreshed = await refreshSession(refreshToken);

      if (refreshed) {
        accessToken = refreshed.accessToken;
        response = await loadRequests(accessToken);
      }
    }

    const body = await response.text();

    const result = new NextResponse(body, {
      status: response.status,
      headers: {
        'Content-Type': response.headers.get('content-type') ?? 'application/json',
        'Cache-Control': 'no-store',
      },
    });

    if (refreshed) {
      result.cookies.set(ACCESS_COOKIE, refreshed.accessToken, cookieOptions);
      result.cookies.set(REFRESH_COOKIE, refreshed.refreshToken, cookieOptions);
    }

    return result;
  } catch {
    return NextResponse.json(
      { detail: 'Unable to load your service requests. Please try again.' },
      { status: 502 },
    );
  }
}
export async function POST(request: Request) {
  try {
    const cookieStore = await cookies();
    let accessToken = cookieStore.get(ACCESS_COOKIE)?.value;
    const refreshToken = cookieStore.get(REFRESH_COOKIE)?.value;

    const payload = await request.formData();

    let refreshed: Awaited<ReturnType<typeof refreshSession>> = null;

    if (!accessToken && refreshToken) {
      refreshed = await refreshSession(refreshToken);
      accessToken = refreshed?.accessToken;
    }

    if (!accessToken) {
      return NextResponse.json(
        { detail: 'Your session has expired. Please sign in again.' },
        { status: 401 },
      );
    }

    const submit = (token: string) =>
      fetch(`${RD_API_BASE_URL}/public/rd-services/requests/with-attachments`, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: payload,
        cache: 'no-store',
      });

    let response = await submit(accessToken);

    if (response.status === 401 && refreshToken) {
      refreshed = await refreshSession(refreshToken);

      if (refreshed) {
        accessToken = refreshed.accessToken;
        response = await submit(accessToken);
      }
    }

    const body = await response.text();

    const result = new NextResponse(body, {
      status: response.status,
      headers: {
        'Content-Type': response.headers.get('content-type') ?? 'application/json',
        'Cache-Control': 'no-store',
      },
    });

    if (refreshed) {
      result.cookies.set(ACCESS_COOKIE, refreshed.accessToken, cookieOptions);
      result.cookies.set(REFRESH_COOKIE, refreshed.refreshToken, cookieOptions);
    }

    return result;
  } catch {
    return NextResponse.json(
      { detail: 'Unable to connect to the request service. Please try again.' },
      { status: 502 },
    );
  }
}