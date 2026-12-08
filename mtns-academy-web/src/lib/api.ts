/** Reads from the backend's `/public/*` surface.
 *
 * Every call is server-side. The revalidate window is passed per call rather
 * than set globally, because a catalogue page and an article have genuinely
 * different staleness budgets.
 *
 * A failed fetch returns an empty result instead of throwing. A marketing page
 * that renders without its course list is a bad page; a marketing page that
 * 500s because the API blinked is an outage. Detail pages are the exception ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â
 * there, a miss must become a real 404 so search engines de-index it.
 */

import { API_BASE_URL } from '@/lib/config';

import type { components } from '@/types/api';

export type Envelope<T> = { statusCode: number; data: T };

export type Paginated<T> = { items: T[]; total: number; offset: number; limit: number };

/** Aliases onto the generated OpenAPI schema, not hand-written duplicates.
 *
 * `npm run gen:types` regenerates `src/types/api.ts` from the backend's
 * /openapi.json. A field renamed or dropped on the server then fails the build
 * here instead of rendering as `undefined` in production.
 *
 * A note on nullability: the schema declares optional fields as nullable, so
 * these types carry `| null`, while the backend's CleanRoute actually strips
 * nulls and sends the key absent. Consumers therefore see `undefined` in
 * practice and `null` per the contract ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â so helpers here accept both rather
 * than betting on which one arrives.
 */
type Schemas = components['schemas'];

export type PublicPrice = Schemas['PublicPrice'];
export type CourseSummary = Schemas['PublicCourseSummary'];
export type CourseDetail = Schemas['PublicCourseDetail'];
export type PublicLesson = Schemas['PublicLesson'];
export type PublicModule = Schemas['PublicModule'];
export type Category = Schemas['PublicCategory'];
export type PostSummary = Schemas['PublicBlogPostSummary'];
export type PostDetail = Schemas['PublicBlogPostResponse'];

const EMPTY: Paginated<never> = { items: [], total: 0, offset: 0, limit: 0 };

async function get<T>(path: string, revalidate: number): Promise<T | null> {
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      next: { revalidate },
      headers: { Accept: 'application/json' },
    });
    if (!response.ok) {
      // Logged, not swallowed. Degrading quietly is right for a marketing page,
      // but a 422 from a limit the API rejects looks exactly like an empty
      // catalogue ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â and that once shipped an empty sitemap.
      console.warn(`API ${response.status} for ${path}`);
      return null;
    }
    const body = (await response.json()) as Envelope<T>;
    return body.data ?? null;
  } catch (error) {
    // Network error, DNS failure, API down. Callers decide what that means.
    console.warn(`API unreachable for ${path}`, error);
    return null;
  }
}

async function getList<T>(path: string, revalidate: number): Promise<Paginated<T>> {
  return (await get<Paginated<T>>(path, revalidate)) ?? (EMPTY as Paginated<T>);
}

function query(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') search.set(key, String(value));
  }
  const encoded = search.toString();
  return encoded ? `?${encoded}` : '';
}

export const CATALOG_REVALIDATE = 300;
export const DETAIL_REVALIDATE = 600;

/** The API's MAX_PAGE_SIZE. Asking for more is a 422, which `getList` would
 *  turn into a silent empty page ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â so a caller that wants everything must
 *  page through rather than pass a large limit. */
export const MAX_PAGE_SIZE = 100;

/** Every page of a list, for the sitemap and for `generateStaticParams`.
 *
 *  Bounded by `maxPages`: an unbounded loop here would let a growing catalogue
 *  turn one build into an unbounded number of API calls. What it drops is
 *  visible in the returned `truncated` flag rather than silent. */
export async function collectAll<T>(
  fetchPage: (params: { limit: number; offset: number }) => Promise<Paginated<T>>,
  maxPages = 10,
): Promise<{ items: T[]; truncated: boolean }> {
  const items: T[] = [];
  for (let page = 0; page < maxPages; page++) {
    const result = await fetchPage({ limit: MAX_PAGE_SIZE, offset: page * MAX_PAGE_SIZE });
    items.push(...result.items);
    if (items.length >= result.total || result.items.length === 0) {
      return { items, truncated: false };
    }
  }
  return { items, truncated: true };
}

export function listCourses(params: { category?: string; search?: string; limit?: number; offset?: number } = {}) {
  return getList<CourseSummary>(`/public/courses${query(params)}`, CATALOG_REVALIDATE);
}

export function getCourse(slug: string) {
  return get<CourseDetail>(`/public/courses/${encodeURIComponent(slug)}`, DETAIL_REVALIDATE);
}

export type PublicCourseReview = {
  uuid: string;
  course_uuid: string;
  rating: number;
  comment: string | null;
};

export async function getCourseReviews(courseUuid: string): Promise<PublicCourseReview[] | null> {
  const path = `/course-reviews/${encodeURIComponent(courseUuid)}`;

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      next: { revalidate: 1 },
      headers: { Accept: 'application/json' },
    });

    if (!response.ok) {
      console.warn(`API ${response.status} for ${path}`);
      return null;
    }

    return (await response.json()) as PublicCourseReview[];
  } catch (error) {
    console.warn(`API unreachable for ${path}`, error);
    return null;
  }
}

export function listCourseCategories(params: { type?: string; limit?: number } = {}) {
  return getList<Category>(`/public/course-categories${query(params)}`, CATALOG_REVALIDATE);
}

export function listPosts(params: { category?: string; search?: string; limit?: number; offset?: number } = {}) {
  return getList<PostSummary>(`/public/blog/posts${query(params)}`, CATALOG_REVALIDATE);
}

export function getPost(slug: string) {
  return get<PostDetail>(`/public/blog/posts/${encodeURIComponent(slug)}`, DETAIL_REVALIDATE);
}

export function listBlogCategories(params: { limit?: number } = {}) {
  return getList<Category>(`/public/blog/categories${query(params)}`, CATALOG_REVALIDATE);
}

export type ConsultancyApplicationQuestion = {
  key: string;
  label: string;
  type: 'text' | 'textarea' | 'long_text' | 'dropdown' | 'select' | 'radio' | 'checkbox' | 'date' | 'file';
  required?: boolean;
  options?: string[];
  placeholder?: string;
};

export type PublicConsultancyService = {
  uuid: string;
  name: string;
  slug: string;
  category?: string | null;
  description?: string | null;
  default_fee: string | number;
  currency: string;
  sort_order?: number;
  application_questions: ConsultancyApplicationQuestion[];
};

export type PublicInstructorProfile = {
  uuid: string;
  slug: string;
  display_name: string;
  professional_title: string;
  bio?: string | null;
  photo_url?: string | null;
  years_experience: number;
  current_position?: string | null;
  organization?: string | null;
  specializations: string[];
  countries: string[];
  universities: string[];
  languages: string[];
  is_featured: boolean;
  services?: PublicConsultancyService[];
};

export type ConsultancySort = 'featured' | 'experience' | 'name';

export type ConsultancyListParams = {
  search?: string;
  country?: string;
  university?: string;
  specialization?: string;
  sort_by?: ConsultancySort;
  offset?: number;
  limit?: number;
};

export function listConsultancyProfiles(params: ConsultancyListParams = {}) {
  return getList<PublicInstructorProfile>(
    `/public/consultancy/profiles${query(params)}`,
    CATALOG_REVALIDATE,
  );
}

export function listConsultancyServices() {
  return getList<PublicConsultancyService>(
    '/public/consultancy/services',
    CATALOG_REVALIDATE,
  );
}

export async function getConsultancyProfile(slug: string): Promise<PublicInstructorProfile | null> {
  const normalizedSlug = decodeURIComponent(slug);
  const path = `/public/consultancy/profiles/${encodeURIComponent(normalizedSlug)}`;

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      cache: 'no-store',
      headers: { Accept: 'application/json' },
    });

    if (!response.ok) {
      console.warn(`Consultancy profile API ${response.status} for ${path}`);
      return null;
    }

    const body = (await response.json()) as Envelope<PublicInstructorProfile>;
    return body.data ?? null;
  } catch (error) {
    console.warn(`Consultancy profile API unreachable for ${path}`, error);
    return null;
  }
}


// ---------- SCHOLARSHIPS ----------

export type ScholarshipFaq = {
  question: string;
  answer: string;
};

export type PublicScholarship = {
  uuid: string;
  slug: string;
  title: string;
  provider: string;
  country: string;
  summary: string;
  description?: string | null;
  funding_type: string;
  degree_levels: string[];
  eligible_nationalities: string[];
  fields_of_study: string[];
  deadline?: string | null;
  start_date?: string | null;
  benefits: string[];
  eligibility: string[];
  required_documents: string[];
  application_steps: string[];
  faqs: ScholarshipFaq[];
  application_url?: string | null;
  official_url?: string | null;
  is_featured: boolean;
};

export type PublicSiteStats = {
  enrollments_total: number;
  it_service_people_total: number;
  rd_service_people_total: number;
};
export type ScholarshipListParams = {
  search?: string;
  country?: string;
  funding_type?: string;
  degree_level?: string;
  nationality?: string;
  opportunity_type?: string;
  offset?: number;
  limit?: number;
};

export function listScholarships(params: ScholarshipListParams = {}) {
  return getList<PublicScholarship>(
    `/public/scholarships${query(params)}`,
    CATALOG_REVALIDATE,
  );
}

export function getPublicSiteStats() {
  return get<PublicSiteStats>("/public/site-stats", CATALOG_REVALIDATE);
}
export function getScholarship(slug: string) {
  return get<PublicScholarship>(
    `/public/scholarships/${encodeURIComponent(slug)}`,
    DETAIL_REVALIDATE,
  );
}
