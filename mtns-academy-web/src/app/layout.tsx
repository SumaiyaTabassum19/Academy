import type { Metadata } from 'next';

import './globals.css';
import { SiteLayout } from '@/components/site-layout';
import { SITE_DESCRIPTION, SITE_NAME, SITE_URL } from '@/lib/config';
import { organizationSchema, websiteSchema } from '@/lib/schema';

export const metadata: Metadata = {
  // Every page's `alternates.canonical` is relative and resolved against this.
  metadataBase: new URL(SITE_URL),
  title: {
    default: `${SITE_NAME} — Courses, counselling, and admissions guidance`,
    template: `%s — ${SITE_NAME}`,
  },
  description: SITE_DESCRIPTION,
  applicationName: SITE_NAME,
  openGraph: { type: 'website', siteName: SITE_NAME, locale: 'en_US' },
  twitter: { card: 'summary_large_image' },
  robots: { index: true, follow: true },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `(function(){try{var t=localStorage.getItem('mtns-public-theme');var d=t?t==='dark':window.matchMedia('(prefers-color-scheme: dark)').matches;document.documentElement.classList.toggle('dark',d);document.documentElement.style.colorScheme=d?'dark':'light';}catch(e){}})();`,
          }}
        />
      </head>
      <body className="flex min-h-dvh flex-col antialiased">
        {/* First focusable element on the page — the a11y budget's cheapest
            point, and invisible until focused. */}
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-primary focus:px-4 focus:py-2 focus:text-primary-foreground"
        >
          Skip to content
        </a>

        <SiteLayout>{children}</SiteLayout>
      </body>
    </html>
  );
}

