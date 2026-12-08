"use client";

import { usePathname } from "next/navigation";

import { JsonLd } from "@/components/jsonld";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { StudentPortalShell } from "@/components/student-portal-shell";
import { organizationSchema, websiteSchema } from "@/lib/schema";

const STUDENT_PORTAL_PATHS = new Set([
  "/dashboard",
  "/my-courses",
  "/my-bookings",
  "/profile",
  "/payments",
  "/security-devices",
  "/my-counseling",
  "/my-services",
  "/consultancy/my-applications",
]);

export function SiteLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isStudentPortal = STUDENT_PORTAL_PATHS.has(pathname) || pathname.startsWith("/counseling/bookings/");

  return (
    <>
      {!isStudentPortal && <SiteHeader />}

      <main id="main" className="flex-1">
        {isStudentPortal ? (
          <StudentPortalShell>{children}</StudentPortalShell>
        ) : (
          children
        )}
      </main>

      {!isStudentPortal && <SiteFooter />}

      <JsonLd data={[organizationSchema(), websiteSchema()]} />
    </>
  );
}