import { RD_API_BASE_URL } from '@/lib/rd-services-api';

export const dynamic = 'force-dynamic';

type Context = { params: Promise<{ token: string }> };

export async function GET(_request: Request, { params }: Context) {
  try {
    const { token } = await params;
    const response = await fetch(
      `${RD_API_BASE_URL}/public/rd-services/track/${encodeURIComponent(token)}`,
      { headers: { Accept: 'application/json' }, cache: 'no-store' },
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
      { detail: 'Unable to load R&D project tracking information. Please try again.' },
      { status: 502 },
    );
  }
}

export async function POST(_request: Request, { params }: Context) {
  try {
    const { token } = await params;
    const response = await fetch(
      `${RD_API_BASE_URL}/public/rd-services/track/${encodeURIComponent(token)}/accept`,
      {
        method: 'POST',
        headers: { Accept: 'application/json' },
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
      { detail: 'Unable to accept the R&D quotation. Please try again.' },
      { status: 502 },
    );
  }
}

