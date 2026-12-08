import type { Metadata } from "next";
import ITDeliveryClient from "../track/delivery-client";

export const metadata: Metadata = {
  title: "IT Service Deliverables",
  robots: { index: false, follow: false },
};

type Props = {
  searchParams: Promise<{ token?: string; delivery_token?: string }>;
};

export default async function ITDeliveryPage({ searchParams }: Props) {
  const params = await searchParams;
  return <ITDeliveryClient token={params.delivery_token ?? params.token ?? ""} />;
}
