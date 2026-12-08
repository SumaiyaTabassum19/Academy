import type { MetadataRoute } from 'next';

import { absoluteUrl } from '@/lib/config';

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: '*',
      allow: '/',
      // Belt and braces alongside each page's own `noindex`: a crawler that
      // never fetches the page cannot index it, and these pages have nothing
      // to offer search in the first place.
      disallow: ['/enrol/', '/dashboard/', '/api/'],
    },
    sitemap: absoluteUrl('/sitemap.xml'),
  };
}
