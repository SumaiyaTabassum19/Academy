import type { Metadata } from 'next';
import Link from 'next/link';

import { JsonLd } from '@/components/jsonld';
import { PostCard } from '@/components/post-card';
import { Breadcrumbs, Container, EmptyState, SectionHeading } from '@/components/ui';
import { listBlogCategories, listPosts } from '@/lib/api';
import { breadcrumbSchema } from '@/lib/schema';

export const metadata: Metadata = {
  title: 'Blog',
  description: 'Admissions guidance, study-abroad notes, and subject explainers from MTNS Academy.',
  alternates: { canonical: '/blog' },
};

export const revalidate = 300; // CATALOG_REVALIDATE; must be a literal for Next to read it

const TRAIL = [
  { name: 'Home', path: '/' },
  { name: 'Blog', path: '/blog' },
];

export default async function BlogPage({ searchParams }: { searchParams: Promise<{ category?: string }> }) {
  const { category } = await searchParams;
  const [posts, categories] = await Promise.all([
    listPosts({ category, limit: 24 }),
    listBlogCategories({ limit: 24 }),
  ]);

  const active = categories.items.find(c => c.slug === category);

  return (
    <Container className="py-12">
      <Breadcrumbs trail={TRAIL} />

      <div className="mt-6">
        <SectionHeading
          title={active ? active.name : 'Blog'}
          description={active?.description ?? `${posts.total} post${posts.total === 1 ? '' : 's'}.`}
        />
      </div>

      {categories.items.length > 0 && (
        <nav aria-label="Filter by category" className="mt-8 flex flex-wrap gap-2">
          <Link
            href="/blog"
            aria-current={category ? undefined : 'page'}
            className={`mtns-cta rounded-full border px-4 py-1.5 text-sm ${
              category ? 'border-border hover:bg-accent' : 'border-primary bg-primary text-primary-foreground'
            }`}
          >
            All
          </Link>
          {categories.items.map(item => (
            <Link
              key={item.slug}
              href={`/blog?category=${encodeURIComponent(item.slug)}`}
              aria-current={category === item.slug ? 'page' : undefined}
              className={`mtns-cta rounded-full border px-4 py-1.5 text-sm ${
                category === item.slug
                  ? 'border-primary bg-primary text-primary-foreground'
                  : 'border-border hover:bg-accent'
              }`}
            >
              {item.name}
            </Link>
          ))}
        </nav>
      )}

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {posts.items.map(post => (
          <PostCard key={post.uuid} post={post} />
        ))}
      </div>

      {posts.items.length === 0 && (
        <div className="mt-8">
          <EmptyState title="No posts yet" description="Articles appear here as they are published." />
        </div>
      )}

      <JsonLd data={breadcrumbSchema(TRAIL)} />
    </Container>
  );
}
