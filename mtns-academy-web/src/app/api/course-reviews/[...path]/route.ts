import { revalidatePath } from "next/cache";
import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { API_BASE_URL } from "@/lib/config";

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

function getEndpoint(path: string[], method: "GET" | "PUT"): string | null {
  if (path.length !== 2 || path[1] !== "me") return null;

  const uuidPattern =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

  if (!uuidPattern.test(path[0])) return null;
  if (method !== "GET" && method !== "PUT") return null;

  return `/course-reviews/${path[0]}/me`;
}

async function refreshSession(refreshToken: string): Promise<TokenPair | null> {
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

async function handle(
  request: NextRequest,
  context: RouteContext,
  method: "GET" | "PUT",
) {
  const { path } = await context.params;
  const endpoint = getEndpoint(path, method);

  if (!endpoint) {
    return NextResponse.json(
      { detail: "Invalid course review endpoint." },
      { status: 404 },
    );
  }

  const cookieStore = await cookies();
  let accessToken = cookieStore.get(ACCESS_COOKIE)?.value;
  const refreshToken = cookieStore.get(REFRESH_COOKIE)?.value;


  let refreshedTokens: TokenPair | null = null;

  // Recover the session when the access cookie is missing.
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

    if (refreshToken) {
      clearTokens(response);
    }

    return response;
  }
  let payload: unknown;

  if (method === "PUT") {
    try {
      payload = await request.json();
    } catch {
      return NextResponse.json(
        { detail: "Invalid JSON request body." },
        { status: 400 },
      );
    }

    const body = payload as { rating?: unknown; comment?: unknown };

    if (
      !Number.isInteger(body?.rating) ||
      Number(body.rating) < 1 ||
      Number(body.rating) > 5 ||
      (body.comment !== undefined &&
        body.comment !== null &&
        typeof body.comment !== "string")
    ) {
      return NextResponse.json(
        { detail: "Rating must be 1-5 and comment must be text." },
        { status: 422 },
      );
    }
  }

  const sendRequest = (token: string) =>
    fetch(`${API_BASE_URL}${endpoint}`, {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        ...(method === "PUT" ? { "Content-Type": "application/json" } : {}),
      },
      ...(method === "PUT" ? { body: JSON.stringify(payload) } : {}),
      cache: "no-store",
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

    const responseBody = await upstream.text();
    const response = new NextResponse(responseBody, {
      status: upstream.status,
      headers: {
        "Content-Type":
          upstream.headers.get("content-type") ?? "application/json",
        "Cache-Control": "no-store",
      },
    });

    if (refreshedTokens) {
      saveTokens(response, refreshedTokens);
    }

    if (upstream.status === 401) {
      clearTokens(response);
    }

    // Refresh the public course catalogue after a review is saved.
    if (method === "PUT" && upstream.ok) {
      revalidatePath("/courses");
    }

    return response;
  } catch {
    return NextResponse.json(
      { detail: "Unable to connect to the course review service." },
      { status: 502 },
    );
  }
}

export async function GET(request: NextRequest, context: RouteContext) {
  return handle(request, context, "GET");
}

export async function PUT(request: NextRequest, context: RouteContext) {
  return handle(request, context, "PUT");
}

