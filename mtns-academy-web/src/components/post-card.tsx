import Link from 'next/link';

import type { PostSummary } from '@/lib/api';
import { formatDate } from '@/lib/format';
import { BLOG_COVER_IMAGES } from '@/lib/blog-cover-images';
import { Badge } from '@/components/ui';

export function PostCard({ post }: { post: PostSummary }) {
  const imageSrc = post.cover_image_url || BLOG_COVER_IMAGES[post.slug];

  return (
    <article className="relative flex flex-col overflow-hidden rounded-[--radius-DEFAULT] border border-border bg-card transition-colors hover:border-primary/40">
      <Link
        href={`/blog/${post.slug}`}
        aria-label={`Read article: ${post.title}`}
        className="block aspect-[16/10] overflow-hidden bg-muted"
      >
        {imageSrc ? (
          <img
            src={imageSrc}
            alt={post.title}
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-500 hover:scale-105"
          />
        ) : (
          <div className="flex h-full items-center justify-center bg-gradient-to-br from-primary/15 via-muted to-primary/5">
            <span className="text-4xl font-bold text-primary/50">MTNS</span>
          </div>
        )}
      </Link>

      <div className="flex flex-1 flex-col p-5">
        <div className="flex flex-wrap gap-1.5">
          {post.categories.slice(0, 2).map(name => (
            <Badge key={name}>{name}</Badge>
          ))}
        </div>

        <h3 className="mt-3 text-lg font-semibold leading-snug">
          <Link href={`/blog/${post.slug}`} className="after:absolute after:inset-0 hover:underline">
            {post.title}
          </Link>
        </h3>

        {post.excerpt && (
          <p className="mt-2 line-clamp-3 text-sm text-muted-foreground">
            {post.excerpt}
          </p>
        )}

        {post.published_at && (
          <time dateTime={post.published_at} className="mt-auto pt-4 text-sm text-muted-foreground">
            {formatDate(post.published_at)}
          </time>
        )}
      </div>
    </article>
  );
}