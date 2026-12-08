import { API_BASE_URL } from "@/lib/config";

export type ServiceCatalogItem = {
  uuid: string;
  slug: string;
  title: string;
  shortTitle: string;
  category: string;
  summary: string;
  description: string;
  idealFor: string[];
  deliverables: string[];
  technologies: string[];
  price: string | null;
  imageUrl: string | null;
  isAvailable: boolean;
  sortOrder: number;
};

type ApiEnvelope<T> = {
  success?: boolean;
  statusCode?: number;
  data: T;
};

type BackendService = {
  uuid: string;
  slug: string;
  title: string;
  short_title?: string | null;
  category: string;
  summary: string;
  description: string;
  ideal_for?: string[] | null;
  deliverables?: string[] | null;
  technologies?: string[] | null;
  price?: string | null;
  image_url?: string | null;
  is_available?: boolean;
  sort_order?: number;
};

function mapService(item: BackendService): ServiceCatalogItem {
  return {
    uuid: item.uuid,
    slug: item.slug,
    title: item.title,
    shortTitle: item.short_title || item.title,
    category: item.category,
    summary: item.summary,
    description: item.description,
    idealFor: item.ideal_for ?? [],
    deliverables: item.deliverables ?? [],
    technologies: item.technologies ?? [],
    price: item.price ?? null,
    imageUrl: item.image_url ?? null,
    isAvailable: item.is_available ?? true,
    sortOrder: item.sort_order ?? 0,
  };
}

async function requestCatalog<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(
      `Service catalog request failed (${response.status}): ${path}`,
    );
  }

  const payload = (await response.json()) as ApiEnvelope<T>;
  return payload.data;
}

export async function getITServiceCatalog(): Promise<ServiceCatalogItem[]> {
  const data = await requestCatalog<{ items: BackendService[] }>(
    "/it-services/catalog/public",
  );
  return (data.items ?? []).map(mapService).filter(item => item.isAvailable);
}

export async function getITServiceCatalogItem(
  slug: string,
): Promise<ServiceCatalogItem | null> {
  try {
    const data = await requestCatalog<BackendService>(
      `/it-services/catalog/public/${encodeURIComponent(slug)}`,
    );
    const service = mapService(data); return service.isAvailable ? service : null;
  } catch (error) {
    if (error instanceof Error && error.message.includes("(404)")) return null;
    throw error;
  }
}

export async function getRDServiceCatalog(): Promise<ServiceCatalogItem[]> {
  const data = await requestCatalog<{ items: BackendService[] }>(
    "/rd-services/catalog/public",
  );
  return (data.items ?? []).map(mapService).filter(item => item.isAvailable);
}

export async function getRDServiceCatalogItem(
  slug: string,
): Promise<ServiceCatalogItem | null> {
  try {
    const data = await requestCatalog<BackendService>(
      `/rd-services/catalog/public/${encodeURIComponent(slug)}`,
    );
    const service = mapService(data); return service.isAvailable ? service : null;
  } catch (error) {
    if (error instanceof Error && error.message.includes("(404)")) return null;
    throw error;
  }
}