import type { Metadata } from "next";
import RDDeliveryClient from "../track/delivery-client";

export const metadata: Metadata = {
  title: "R&D Service Deliverables",
  robots: { index: false, follow: false },
};

type Props = {
  searchParams: Promise<{ token?: string; delivery_token?: string }>;
};

export default async function RDDeliveryPage({ searchParams }: Props) {
  const params = await searchParams;
  return <RDDeliveryClient token={params.delivery_token ?? params.token ?? ""} />;
}
