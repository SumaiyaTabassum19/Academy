"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAVIGATION = [
  { href: "/", label: "Home", external: true },
  { href: "/profile", label: "My Profile" },
  { href: "/my-courses", label: "My Course" },
  { href: "/my-bookings", label: "My Booking" },
  {
    label: "My Service",
    children: [
      { href: "/my-services#it-services", label: "IT Service Requests" },
      { href: "/my-services#rd-services", label: "R&D Service Requests" },
    ],
  },
  { href: "/payments", label: "My Payments" },
  { href: "/my-scholarship-applications", label: "Scholarship" },
  { href: "/security-devices", label: "Security & Devices" },
];

export function StudentPortalShell({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();

  async function handleLogout() {
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
        credentials: "include",
      });
    } finally {
      window.location.assign("/login");
    }
  }

  return (
    <div className="mx-auto flex min-h-dvh w-full max-w-[1440px] flex-col gap-5 px-4 py-5 sm:px-6 lg:min-h-[calc(100dvh-2rem)] lg:flex-row lg:gap-7 lg:px-8">
      <aside className="flex w-full shrink-0 flex-col rounded-2xl border border-border bg-card p-4 lg:sticky lg:top-5 lg:h-[calc(100dvh-2.5rem)] lg:w-64">
        <Link href="/" className="flex shrink-0 items-center gap-3 px-2 py-3">
          <span className="flex size-10 items-center justify-center rounded-xl bg-primary text-lg font-bold text-primary-foreground">
            M
          </span>
          <span className="min-w-0">
            <span className="block text-base font-bold text-foreground">
              MTNS Academy
            </span>
            <span className="block text-xs text-muted-foreground">
              Student Portal
            </span>
          </span>
        </Link>

        <div className="my-4 shrink-0 border-t border-border" />

        <nav
          aria-label="Student navigation"
          className="min-h-0 flex-1 space-y-1 overflow-y-auto overscroll-contain py-1"
        >
          {NAVIGATION.map((item) => {
            if ("children" in item && item.children) {
              const serviceActive = pathname === "/my-services";

              return (
                <div key={item.label} className="py-1">
                  <p className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold text-foreground">
                    <span aria-hidden="true" className="size-2 shrink-0 rounded-full bg-current opacity-60" />
                    {item.label}
                  </p>
                  <div className="ml-5 space-y-1 border-l border-border pl-3">
                    {item.children.map((child) => (
                      <Link
                        key={child.href}
                        href={child.href}
                        aria-current={serviceActive ? "page" : undefined}
                        className={`block rounded-lg px-3 py-2 text-sm transition-colors ${
                          serviceActive
                            ? "font-semibold text-primary"
                            : "text-muted-foreground hover:bg-muted hover:text-foreground"
                        }`}
                      >
                        {child.label}
                      </Link>
                    ))}
                  </div>
                </div>
              );
            }

            const active =
              pathname === item.href ||
              (item.href !== "/" && pathname.startsWith(`${item.href}/`));

            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground"
                }`}
              >
                <span aria-hidden="true" className="size-2 shrink-0 rounded-full bg-current opacity-60" />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="mt-4 shrink-0 border-t border-border pt-4">
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium text-red-600 transition-colors hover:bg-red-50 dark:hover:bg-red-950/30"
          >
            <span aria-hidden="true" className="size-2 shrink-0 rounded-full bg-current opacity-60" />
            Logout
          </button>
        </div>
      </aside>

      <section className="min-w-0 flex-1">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-card px-5 py-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              MTNS Academy
            </p>
            <p className="text-lg font-semibold text-foreground">
              Student Portal
            </p>
          </div>
          <Link
            href="/"
            className="rounded-xl border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-muted"
          >
            Home
          </Link>
        </div>

        {children}
      </section>
    </div>
  );
}