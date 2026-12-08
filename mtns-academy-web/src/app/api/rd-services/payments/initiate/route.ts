import { RD_API_BASE_URL } from '@/lib/rd-services-api';

export const dynamic = 'force-dynamic';

export async function POST(request: Request) {
  try {
    const payload = await request.json();
    const response = await fetch(
      `${RD_API_BASE_URL}/public/rd-services/payments/initiate`,
      {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
        cache: 'no-store',
      },
    );
    return new Response(await response.text(), {
      status: response.status,
      headers: {
        'Content-Type': response.headers.get('content-type') ?? 'application/json',
        'Cache-Control': 'no-store',
      },
    });
  } catch {
    return Response.json(
      { detail: 'Unable to initiate R&D payment. Please try again.' },
      { status: 502 },
    );
  }
}

