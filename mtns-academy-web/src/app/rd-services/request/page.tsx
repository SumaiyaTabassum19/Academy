import type { Metadata } from "next";
import Link from "next/link";
import { Badge, Breadcrumbs, Container, SectionHeading } from "@/components/ui";
import { getRDServiceCatalog } from "@/lib/service-catalog";
import RDServiceRequestForm from "./request-form";

export const metadata: Metadata = {
  title: "Submit an R&D Request | MTNS Academy",
  description: "Submit your research, academic or technology development requirements to MTNS Academy.",
  alternates: { canonical: "/rd-services/request" }
};

export default async function RDServiceRequestPage({
  searchParams
}: {
  searchParams: Promise<{ service?: string }>;
}) {
  const params = await searchParams;
  const rdServices = await getRDServiceCatalog();
  const selectedService = rdServices.some(item => item.slug === params.service) ? params.service! : "";

  return (
    <main className="py-12 md:py-16">
      <Container>
        <Breadcrumbs trail={[
          { name: "Home", path: "/" },
          { name: "R&D Services", path: "/rd-services" },
          { name: "Submit Request", path: "/rd-services/request" }
        ]} />
        <div className="mt-8 max-w-3xl">
          <Badge>Research & Development</Badge>
          <SectionHeading
            title="Tell us about your research requirements"
            description="Share your objectives and requirements. Our team will review your request and contact you about the next steps."
          />
        </div>
        <div className="mt-10 rounded-2xl border border-border bg-card p-6 shadow-sm md:p-9">
          <RDServiceRequestForm
            services={rdServices.map(({ slug, title }) => ({ slug, title }))}
            selectedService={selectedService}
          />
        </div>
        <p className="mt-6 text-sm text-muted-foreground">
          Want to review our services first? <Link href="/rd-services" className="font-semibold text-primary">Explore R&D Services</Link>.
        </p>
      </Container>
    </main>
  );
}


