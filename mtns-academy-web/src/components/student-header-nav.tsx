'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

type NavItem = { href: string; label: string };

type Props = {
  visitorItems: NavItem[];
  menuClass: string;
};

function collectRoles(value: unknown, output: string[] = []): string[] {
  if (typeof value === 'string') {
    output.push(value.toLowerCase());
    return output;
  }

  if (Array.isArray(value)) {
    for (const item of value) collectRoles(item, output);
    return output;
  }

  if (value && typeof value === 'object') {
    const record = value as Record<string, unknown>;

    for (const key of ['name', 'slug', 'code', 'role']) {
      if (typeof record[key] === 'string') {
        output.push(String(record[key]).toLowerCase());
      }
    }

    for (const key of ['data', 'roles', 'items', 'user_roles']) {
      if (record[key] !== undefined) collectRoles(record[key], output);
    }
  }

  return output;
}

export function StudentHeaderNav({ visitorItems, menuClass }: Props) {
  const [isStudent, setIsStudent] = useState(false);
  const pathname = usePathname();

  useEffect(() => {
    let active = true;

    fetch('/api/auth/me/roles', { cache: 'no-store' })
      .then(async response => {
        if (!response.ok) return null;
        return response.json();
      })
      .then(body => {
        if (!active || !body) return;
        setIsStudent(collectRoles(body).includes('student'));
      })
      .catch(() => {
        if (active) setIsStudent(false);
      });

    return () => { active = false; };
  }, []);

  const items = visitorItems.filter(
    item => !(pathname.startsWith('/ncourse/') && item.href === '/profile')
  );

  const moreItems = items.filter(item =>
    ['/blog', '/about', '/career'].includes(item.href)
  );

  const primaryItems = items.filter(item =>
    !['/blog', '/about', '/career'].includes(item.href)
  );

  const moreActive = moreItems.some(item => pathname === item.href || pathname.startsWith(`${item.href}/`));

  return (
    <>
      <nav aria-label="Main" className="hidden items-center justify-center gap-1 lg:flex">
        {primaryItems.map(item => (
          <Link key={item.href} href={item.href} className={menuClass}>
            {item.label}
          </Link>
        ))}

        {moreItems.length > 0 && (
          <details className="group relative">
            <summary className={`${menuClass} cursor-pointer list-none [&::-webkit-details-marker]:hidden`}>
              More <span aria-hidden="true" className="ml-1 text-xs">▼</span>
            </summary>
            <div className="absolute right-0 top-full z-50 mt-2 min-w-40 rounded-xl border border-border bg-background p-2 shadow-xl">
              {moreItems.map(item => (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`block rounded-lg px-4 py-3 text-sm font-medium no-underline transition-colors hover:bg-muted hover:text-foreground ${
                    pathname === item.href || pathname.startsWith(`${item.href}/`)
                      ? 'bg-muted text-foreground'
                      : 'text-muted-foreground'
                  }`}
                >
                  {item.label}
                </Link>
              ))}
            </div>
          </details>
        )}
      </nav>

      <details className="relative lg:hidden">
        <summary className="flex min-h-10 cursor-pointer list-none items-center gap-2 rounded-lg border border-border px-3 text-sm font-medium text-foreground transition-colors hover:bg-muted [&::-webkit-details-marker]:hidden">
          <span aria-hidden="true" className="text-base">☰</span>
        </summary>
        <nav
          aria-label="Mobile navigation"
          className="absolute right-0 top-full z-50 mt-2 max-h-[calc(100dvh-5rem)] w-64 max-w-[calc(100vw-2rem)] overflow-y-auto rounded-xl border border-border bg-background p-2 shadow-xl"
        >
          {primaryItems.map(item => (
            <Link
              key={item.href}
              href={item.href}
              className="block rounded-lg px-4 py-3 text-sm font-medium text-muted-foreground no-underline transition-colors hover:bg-muted hover:text-foreground"
            >
              {item.label}
            </Link>
          ))}

          {moreItems.length > 0 && (
            <details className="group rounded-lg">
              <summary className="flex cursor-pointer list-none items-center justify-between rounded-lg px-4 py-3 text-sm font-semibold text-foreground hover:bg-muted [&::-webkit-details-marker]:hidden">
                More
                <span aria-hidden="true" className="text-xs">▼</span>
              </summary>
              <div className="border-l border-border ml-4 pl-2">
                {moreItems.map(item => (
                  <Link
                    key={item.href}
                    href={item.href}
                    className="block rounded-lg px-4 py-3 text-sm font-medium text-muted-foreground no-underline transition-colors hover:bg-muted hover:text-foreground"
                  >
                    {item.label}
                  </Link>
                ))}
              </div>
            </details>
          )}
        </nav>
      </details>
    </>
  );
}