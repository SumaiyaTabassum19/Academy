import { createFileRoute } from "@tanstack/react-router";
import { ServiceCatalogManager } from "@/components/service-catalog-manager";

export const Route = createFileRoute("/_authenticated/rd-service-catalog")({
  component: () => <ServiceCatalogManager kind="rd-services" title="R&D Services Catalog" />,
});