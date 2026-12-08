/** schema.org payloads.
 *
 * `Course` carries `offers` deliberately: Google's Course rich result requires
 * it, which is the concrete reason course pricing had to ship before SEO.
 */

import { absoluteUrl, SITE_DESCRIPTION, SITE_NAME, SITE_URL } from '@/lib/config';
import { plainText } from '@/lib/format';
import type { CourseDetail, CourseSummary, PostDetail } from '@/lib/api';

export function organizationSchema() {
  return {
    '@context': 'https://schema.org',
    '@type': 'EducationalOrganization',
    name: SITE_NAME,
    url: SITE_URL,
    description: SITE_DESCRIPTION,
    address: { '@type': 'PostalAddress', addressCountry: 'BD' },
  };
}

export function websiteSchema() {
  return {
    '@context': 'https://schema.org',
    '@type': 'WebSite',
    name: SITE_NAME,
    url: SITE_URL,
    potentialAction: {
      '@type': 'SearchAction',
      target: { '@type': 'EntryPoint', urlTemplate: absoluteUrl('/courses?search={search_term_string}') },
      'query-input': 'required name=search_term_string',
    },
  };
}

export function courseSchema(course: CourseDetail | CourseSummary) {
  const offers = course.price
    ? {
        '@type': 'Offer',
        price: course.price.total_price,
        priceCurrency: course.price.currency,
        availability: 'https://schema.org/InStock',
        url: absoluteUrl(`/courses/${course.slug}`),
        category: 'Paid',
      }
    : {
        '@type': 'Offer',
        price: '0',
        priceCurrency: 'BDT',
        availability: 'https://schema.org/InStock',
        url: absoluteUrl(`/courses/${course.slug}`),
        category: 'Free',
      };

  return {
    '@context': 'https://schema.org',
    '@type': 'Course',
    name: course.name,
    description: course.description ?? SITE_DESCRIPTION,
    url: absoluteUrl(`/courses/${course.slug}`),
    provider: { '@type': 'EducationalOrganization', name: SITE_NAME, url: SITE_URL },
    // Required alongside `offers` for the Course rich result to validate.
    hasCourseInstance: {
      '@type': 'CourseInstance',
      courseMode: 'Online',
      courseWorkload: course.duration ? `PT${course.duration}M` : undefined,
    },
    offers,
    inLanguage: 'en',
  };
}

export function blogPostingSchema(post: PostDetail) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BlogPosting',
    headline: post.title,
    description: post.excerpt ?? plainText(post.content, 160),
    url: absoluteUrl(`/blog/${post.slug}`),
    datePublished: post.published_at,
    image: post.cover_image_url ? [post.cover_image_url] : undefined,
    publisher: { '@type': 'Organization', name: SITE_NAME, url: SITE_URL },
    mainEntityOfPage: { '@type': 'WebPage', '@id': absoluteUrl(`/blog/${post.slug}`) },
    keywords: post.categories.join(', ') || undefined,
    inLanguage: 'en',
  };
}

export function breadcrumbSchema(trail: { name: string; path: string }[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: trail.map((crumb, index) => ({
      '@type': 'ListItem',
      position: index + 1,
      name: crumb.name,
      item: absoluteUrl(crumb.path),
    })),
  };
}
