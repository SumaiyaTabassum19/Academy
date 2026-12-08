import { NextResponse } from "next/server";
import { API_BASE_URL } from "@/lib/config";

export async function GET(
  _request: Request,
  context: { params: Promise<{ token: string }> }
) {
  const { token } = await context.params;
  const response = await fetch(
    `${API_BASE_URL}/public/rd-services/delivery-tracking/${encodeURIComponent(token)}`,
    { cache: "no-store" }
  );
  const body = await response.text();

  return new NextResponse(body, {
    status: response.status,
    headers: {
      "Content-Type": response.headers.get("content-type") ?? "application/json",
      "Cache-Control": "no-store",
    },
  });
}

