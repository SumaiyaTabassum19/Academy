import { createFileRoute } from "@tanstack/react-router";
import { ServiceCatalogManager } from "@/components/service-catalog-manager";

export const Route = createFileRoute("/_authenticated/it-service-catalog")({
  component: () => <ServiceCatalogManager kind="it-services" title="IT Services Catalog" />,
});