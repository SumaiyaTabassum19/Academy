import { NextResponse } from 'next/server';
import { cookies } from 'next/headers';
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

async function refreshSession(refreshToken: string) {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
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
    ) return null;

    return {
      accessToken: data.access_token as string,
      refreshToken: data.refresh_token as string,
    };
  } catch {
    return null;
  }
}

export async function GET(
  _request: Request,
  context: { params: Promise<{ deliverable_uuid: string }> },
) {
  try {
    const { deliverable_uuid } = await context.params;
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

    const submit = (token: string) =>
      fetch(
        `${API_BASE_URL}/it-services/deliverables/${encodeURIComponent(deliverable_uuid)}/download`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
          cache: 'no-store',
        },
      );

    let response = await submit(accessToken);

    if (response.status === 401 && refreshToken) {
      refreshed = await refreshSession(refreshToken);
      if (refreshed) {
        accessToken = refreshed.accessToken;
        response = await submit(accessToken);
      }
    }

    const result = new NextResponse(response.body, {
      status: response.status,
      headers: {
        'Content-Type': response.headers.get('content-type') ?? 'application/octet-stream',
        'Content-Disposition': response.headers.get('content-disposition') ?? 'attachment',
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
      { detail: 'Unable to download the service deliverable.' },
      { status: 502 },
    );
  }
}