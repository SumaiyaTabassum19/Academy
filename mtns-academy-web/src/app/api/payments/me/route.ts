import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { API_BASE_URL } from "@/lib/config";

export async function GET() {
  const cookieStore = await cookies();
  const accessToken = cookieStore.get("mtns_access_token")?.value;

  if (!accessToken) {
    return NextResponse.json(
      { message: "Please sign in to view your payments." },
      { status: 401 },
    );
  }

  try {
    const response = await fetch(`${API_BASE_URL}/payments/me?limit=100`, {
      headers: {
        Accept: "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      cache: "no-store",
    });

    const body: unknown = await response.json().catch(() => null);

    if (!response.ok) {
      return NextResponse.json(
        body ?? { message: "Unable to load your payments." },
        { status: response.status },
      );
    }

    return NextResponse.json(body ?? { items: [] });
  } catch (error) {
    console.error("Student payments API error:", error);

    return NextResponse.json(
      { message: "Unable to connect to the payment service." },
      { status: 503 },
    );
  }
}