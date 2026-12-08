import Link from 'next/link';

import { SITE_NAME } from '@/lib/config';
import { Container } from '@/components/ui';
import { ThemeToggle } from '@/components/theme-toggle';
import { StudentHeaderNav } from '@/components/student-header-nav';

const NAV = [
  { href: '/it-services', label: 'IT Service' },
  { href: '/rd-services', label: 'R&D Service' },
  { href: '/courses', label: 'Course' },
  { href: '/scholarships', label: 'Scholarship' },
  { href: '/guidancehub', label: 'Consultancy' },
  { href: '/blog', label: 'Blog' },
  { href: '/about', label: 'About' },
  { href: '/career', label: 'Career' },
];

export function SiteHeader() {
  const menuClass =
    "inline-flex min-h-10 items-center justify-center whitespace-nowrap rounded-lg border border-transparent px-3 py-2 text-sm font-medium text-muted-foreground no-underline decoration-transparent transition-all duration-200 hover:border-border hover:bg-muted hover:text-foreground hover:no-underline focus:no-underline";

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background/95 text-foreground backdrop-blur">
      <Container className="grid min-h-[68px] grid-cols-[1fr_auto] items-center gap-3 py-2 lg:grid-cols-[auto_1fr_auto] lg:gap-5">
        <Link
          href="/"
          className="text-lg font-bold tracking-tight text-foreground transition-colors hover:text-primary"
        >
          {SITE_NAME}
        </Link>

        <StudentHeaderNav visitorItems={NAV} menuClass={menuClass} />

        <div className="col-start-2 flex shrink-0 items-center gap-2 lg:col-start-3">
          <Link
            href="/login"
            className="inline-flex min-h-10 items-center justify-center rounded-lg border border-border px-3 py-2 text-sm font-medium text-foreground transition-colors hover:bg-muted"
          >
            Login
          </Link>
          <Link
            href="/register"
            className="mtns-cta inline-flex min-h-10 items-center justify-center rounded-lg px-3 py-2 text-sm font-semibold"
          >
            Register
          </Link>
          <ThemeToggle />
        </div>
      </Container>
    </header>
  );
}
export function SiteFooter() {
  const footerGroups = [
    {
      title: 'Learning',
      links: NAV.filter(item =>
        ['/courses', '/scholarships', '/blog'].includes(item.href)
      ),
    },
    {
      title: 'Our Services',
      links: NAV.filter(item =>
        ['/it-services', '/rd-services', '/consultancy', '/counseling'].includes(item.href)
      ),
    },
    {
      title: 'Company',
      links: NAV.filter(item => ['/about', '/career'].includes(item.href)),
    },
  ];

  return (
    <footer className="mt-24 border-t border-[var(--footer-border)] bg-[var(--footer)] text-[var(--footer-foreground)]">
      <Container className="py-14 sm:py-16">
        <div className="grid gap-12 sm:grid-cols-2 lg:grid-cols-[1.7fr_1fr_1fr_0.8fr] lg:gap-10">
          <div className="max-w-sm">
            <Link
              href="/"
              className="inline-flex text-2xl font-extrabold tracking-tight text-[var(--footer-foreground)] transition-colors hover:text-primary"
            >
              {SITE_NAME}
              <span className="ml-1 text-primary">.</span>
            </Link>

            <p className="mt-5 text-sm leading-7 text-muted-foreground">
              Connecting learners with education, research, and technology
              opportunities through learning and digital services.
            </p>

            <div className="mt-6 inline-flex items-center gap-2 rounded-full border border-[var(--footer-border)] px-3 py-2 text-xs font-medium text-muted-foreground">
              <span className="h-2 w-2 rounded-full bg-primary" />
              Dhaka, Bangladesh
            </div>
          </div>

          {footerGroups.map(group => (
            <nav
              key={group.title}
              aria-label={group.title}
              className="flex flex-col items-start"
            >
              <h2 className="mb-5 text-sm font-bold tracking-wide text-[var(--footer-foreground)]">
                {group.title}
              </h2>

              <ul className="flex flex-col items-start gap-3.5">
                {group.links.map(item => (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      className="text-sm text-muted-foreground transition-colors hover:text-primary"
                    >
                      {item.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>

        <div className="mt-12 flex flex-col gap-4 border-t border-[var(--footer-border)] pt-7 text-sm text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
          <p>
            Â© {new Date().getFullYear()} {SITE_NAME}. All rights reserved.
          </p>

          <nav aria-label="Footer navigation" className="flex flex-wrap gap-x-5 gap-y-2">
            {NAV.map(item => (
              <Link
                key={item.href}
                href={item.href}
                className="transition-colors hover:text-primary"
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </div>
      </Container>
    </footer>
  );
}



