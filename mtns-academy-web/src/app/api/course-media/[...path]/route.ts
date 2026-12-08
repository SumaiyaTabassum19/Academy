import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { API_BASE_URL } from "@/lib/config";

export const dynamic = "force-dynamic";

const ACCESS_COOKIE = "mtns_access_token";
const REFRESH_COOKIE = "mtns_refresh_token";

const cookieOptions = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "lax" as const,
  path: "/",
};

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

type TokenPair = {
  access_token: string;
  refresh_token?: string;
};

async function readJson(response: Response): Promise<any> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function saveTokens(response: NextResponse, tokens: TokenPair) {
  response.cookies.set(ACCESS_COOKIE, tokens.access_token, cookieOptions);

  if (tokens.refresh_token) {
    response.cookies.set(REFRESH_COOKIE, tokens.refresh_token, cookieOptions);
  }
}

function clearTokens(response: NextResponse) {
  response.cookies.set(ACCESS_COOKIE, "", {
    ...cookieOptions,
    maxAge: 0,
  });

  response.cookies.set(REFRESH_COOKIE, "", {
    ...cookieOptions,
    maxAge: 0,
  });
}

async function refreshSession(
  refreshToken: string,
): Promise<TokenPair | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: "no-store",
    });

    if (!response.ok) return null;

    const body = await readJson(response);
    const data = body?.data ?? body;

    if (!data?.access_token) return null;

    return {
      access_token: data.access_token,
      refresh_token: data.refresh_token,
    };
  } catch {
    return null;
  }
}

function resolveEndpoint(path: string[]): string | null {
  const isManifest =
    path.length === 6 &&
    path[0] === "courses" &&
    path[2] === "lessons" &&
    path[4] === "media" &&
    path[5] === "manifest";

  const isSegment =
    path.length === 7 &&
    path[0] === "courses" &&
    path[2] === "lessons" &&
    path[4] === "media" &&
    path[5] === "segments" &&
    /^segment_\d{5}\.ts$/.test(path[6]);

  if (!isManifest && !isSegment) return null;

  const uuidPattern =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

  if (!uuidPattern.test(path[1])) return null;
  if (!/^[A-Za-z0-9_-]{1,128}$/.test(path[3])) return null;

  const encoded = path.map((part) => encodeURIComponent(part)).join("/");

  return `/enrollments/${encoded}`;
}

async function handle(request: NextRequest, context: RouteContext) {
  if (request.method !== "GET") {
    return NextResponse.json(
      { detail: "Method not allowed." },
      { status: 405 },
    );
  }

  const { path } = await context.params;
  const endpoint = resolveEndpoint(path);

  if (!endpoint) {
    return NextResponse.json(
      { detail: "Invalid course media endpoint." },
      { status: 404 },
    );
  }

  const cookieStore = await cookies();
  let accessToken = cookieStore.get(ACCESS_COOKIE)?.value;
  const refreshToken = cookieStore.get(REFRESH_COOKIE)?.value;

  let refreshedTokens: TokenPair | null = null;

  if (!accessToken && refreshToken) {
    refreshedTokens = await refreshSession(refreshToken);

    if (refreshedTokens) {
      accessToken = refreshedTokens.access_token;
    }
  }

  if (!accessToken) {
    const response = NextResponse.json(
      { detail: "Authentication required." },
      { status: 401 },
    );

    if (refreshToken) clearTokens(response);
    return response;
  }

  const sendRequest = (token: string) =>
    fetch(`${API_BASE_URL}${endpoint}`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: request.headers.get("accept") ?? "*/*",
      },
      cache: "no-store",
      redirect: "manual",
    });

  try {
    let upstream = await sendRequest(accessToken);

    if (upstream.status === 401 && refreshToken && !refreshedTokens) {
      refreshedTokens = await refreshSession(refreshToken);

      if (refreshedTokens) {
        accessToken = refreshedTokens.access_token;
        upstream = await sendRequest(accessToken);
      }
    }

    const headers = new Headers();
    const contentType = upstream.headers.get("content-type");

    if (contentType) headers.set("Content-Type", contentType);

    for (const name of [
      "content-length",
      "content-range",
      "accept-ranges",
    ]) {
      const value = upstream.headers.get(name);
      if (value) headers.set(name, value);
    }

    headers.set("Cache-Control", "private, no-store, no-cache, must-revalidate");
    headers.set("X-Content-Type-Options", "nosniff");

    const response = new NextResponse(upstream.body, {
      status: upstream.status,
      headers,
    });

    if (refreshedTokens) {
      saveTokens(response, refreshedTokens);
    }

    if (upstream.status === 401) {
      clearTokens(response);
    }

    return response;
  } catch {
    return NextResponse.json(
      { detail: "Unable to connect to the protected course media service." },
      { status: 502 },
    );
  }
}

export async function GET(request: NextRequest, context: RouteContext) {
  return handle(request, context);
}
