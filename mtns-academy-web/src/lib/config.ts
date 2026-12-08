/** Runtime configuration, read once and validated at import.
 *
 * `API_BASE_URL` is deliberately *not* `NEXT_PUBLIC_`: every read of the API in
 * this app happens in a server component, so the browser never needs the URL and
 * an internal address stays internal.
 */

function required(name: string, value: string | undefined, fallback?: string): string {
  const resolved = value ?? fallback;
  if (!resolved) {
    throw new Error(`Missing required environment variable ${name}. See .env.example.`);
  }
  return resolved.replace(/\/+$/, '');
}

export const API_BASE_URL = required('API_BASE_URL', process.env.API_BASE_URL, 'http://localhost:8000/api/v1');

export const SITE_URL = required(
  'NEXT_PUBLIC_SITE_URL',
  process.env.NEXT_PUBLIC_SITE_URL,
  'http://localhost:3000',
);

export const SITE_NAME = process.env.NEXT_PUBLIC_SITE_NAME ?? 'MTNS Academy';

export const DASHBOARD_URL = required(
  'DASHBOARD_URL',
  process.env.DASHBOARD_URL,
  'http://localhost:5173',
);

export const SITE_DESCRIPTION =
  'Academic and professional courses, one-to-one counselling, and admissions guidance for students in Bangladesh.';

/** Absolute URL for canonicals, sitemap entries, and JSON-LD. */
export function absoluteUrl(path: string): string {
  return `${SITE_URL}${path.startsWith('/') ? path : `/${path}`}`;
}
