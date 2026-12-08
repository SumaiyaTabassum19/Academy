import type { Metadata } from 'next';
import { notFound } from 'next/navigation';

import { JsonLd } from '@/components/jsonld';
import { Badge, Breadcrumbs, Container } from '@/components/ui';
import { getPost, listPosts, MAX_PAGE_SIZE } from '@/lib/api';
import { formatDate, plainText } from '@/lib/format';
import { blogPostingSchema, breadcrumbSchema } from '@/lib/schema';

export const revalidate = 600; // DETAIL_REVALIDATE; must be a literal for Next to read it

export async function generateStaticParams() {
  const posts = await listPosts({ limit: MAX_PAGE_SIZE });
  return posts.items.map(post => ({ slug: post.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const post = await getPost(slug);
  if (!post) return { title: 'Post not found', robots: { index: false, follow: false } };

  const description = post.excerpt ?? plainText(post.content, 160);
  return {
    title: post.title,
    description,
    alternates: { canonical: `/blog/${post.slug}` },
    openGraph: {
      type: 'article',
      title: post.title,
      description,
      url: `/blog/${post.slug}`,
      publishedTime: post.published_at ?? undefined,
      images: post.cover_image_url ? [post.cover_image_url] : undefined,
    },
  };
}

export default async function PostPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const post = await getPost(slug);
  if (!post) notFound();

  const trail = [
    { name: 'Home', path: '/' },
    { name: 'Blog', path: '/blog' },
    { name: post.title, path: `/blog/${post.slug}` },
  ];

  return (
    <Container className="py-12">
      <Breadcrumbs trail={trail} />

      <article className="mx-auto mt-6 max-w-3xl">
        <div className="flex flex-wrap gap-1.5">
          {post.categories.map(name => (
            <Badge key={name}>{name}</Badge>
          ))}
        </div>

        <h1 className="mt-4 text-3xl font-semibold tracking-tight sm:text-4xl">{post.title}</h1>

        {post.published_at && (
          <time dateTime={post.published_at} className="mt-3 block text-sm text-muted-foreground">
            {formatDate(post.published_at)}
          </time>
        )}

        {post.excerpt && <p className="mt-6 text-lg text-muted-foreground">{post.excerpt}</p>}

        {/* Body HTML is written by authenticated staff through the admin, which
            is the trust boundary this relies on. If contributor accounts are
            ever opened up more widely, this needs sanitising server-side. */}
        <div className="prose mt-8 max-w-none" dangerouslySetInnerHTML={{ __html: post.content }} />
      </article>

      <JsonLd data={[blogPostingSchema(post), breadcrumbSchema(trail)]} />
    </Container>
  );
}
