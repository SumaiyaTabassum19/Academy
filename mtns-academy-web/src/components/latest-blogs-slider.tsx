'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';

import type { PostSummary } from '@/lib/api';
import { formatDate } from '@/lib/format';
import { BLOG_COVER_IMAGES } from '@/lib/blog-cover-images';



export function LatestBlogsSlider({ posts }: { posts: PostSummary[] }) {
  const sliderRef = useRef<HTMLDivElement>(null);
  const [isPaused, setIsPaused] = useState(false);

  useEffect(() => {
    if (posts.length < 2 || isPaused) return;

    const slider = sliderRef.current;
    if (!slider) return;

    const timer = window.setInterval(() => {
      const firstCard = slider.querySelector<HTMLElement>('[data-blog-card]');
      if (!firstCard) return;

      const cardWidth = firstCard.getBoundingClientRect().width;
      const styles = window.getComputedStyle(slider);
      const gap = parseFloat(styles.columnGap || styles.gap || '0') || 0;
      const step = cardWidth + gap;
      const maxScroll = slider.scrollWidth - slider.clientWidth;

      if (slider.scrollLeft >= maxScroll - 5) {
        slider.scrollTo({ left: 0, behavior: 'smooth' });
      } else {
        slider.scrollBy({ left: step, behavior: 'smooth' });
      }
    }, 4000);

    return () => window.clearInterval(timer);
  }, [posts.length, isPaused]);

  if (!posts.length) return null;

  return (
    <section className="overflow-hidden border-y border-border bg-muted/30 py-16 sm:py-20">
      <div className="mx-auto w-full max-w-6xl px-4 sm:px-6">

        <div className="mb-8">
          <p className="text-sm font-semibold uppercase tracking-[0.18em] text-primary">
            MTNS Academy Insights
          </p>

          <h2 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">
            Read our latest Blogs
          </h2>

          <p className="mt-3 max-w-2xl text-muted-foreground">
            Explore admission guidance, career insights, technology, and educational resources.
          </p>
        </div>

        <div
          ref={sliderRef}
          aria-label="Latest blog articles"
          onMouseEnter={() => setIsPaused(true)}
          onMouseLeave={() => setIsPaused(false)}
          className="flex snap-x snap-mandatory gap-5 overflow-x-auto scroll-smooth pb-4 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
        >
          {posts.map((post) => (
            <article
              data-blog-card
              key={post.uuid}
              className="group relative flex min-w-0 flex-[0_0_88%] snap-start flex-col overflow-hidden rounded-2xl border border-border bg-card transition-all duration-300 hover:-translate-y-1 hover:shadow-lg sm:flex-[0_0_48%] lg:flex-[0_0_32%]"
            >
              <Link
                href="/blog"
                aria-label={`Read article: ${post.title}`}
                className="relative block aspect-[16/10] overflow-hidden bg-muted"
              >
                {(post.cover_image_url || BLOG_COVER_IMAGES[post.slug]) ? (
                  <img
                    src={post.cover_image_url || BLOG_COVER_IMAGES[post.slug]}
                    alt={post.title}
                    loading="lazy"
                    className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
                  />
                ) : (
                  <div className="flex h-full items-center justify-center bg-gradient-to-br from-primary/15 via-muted to-primary/5">
                    <span className="text-4xl font-bold text-primary/50">
                      MTNS
                    </span>
                  </div>
                )}
              </Link>

              <div className="flex flex-1 flex-col p-5 sm:p-6">

                {post.published_at && (
                  <time
                    dateTime={post.published_at}
                    className="mt-4 text-xs text-muted-foreground"
                  >
                    {formatDate(post.published_at)}
                  </time>
                )}

                <h3 className="mt-3 line-clamp-2 min-h-[3.5rem] text-lg font-semibold leading-snug transition-colors group-hover:text-primary">
                  <Link href="/blog">
                    {post.title}
                  </Link>
                </h3>


                <Link
                  href="/blog"
                  className="mtns-cta mt-auto inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm font-semibold"
                >
                  Read Article <span aria-hidden="true">&#8594;</span>
                </Link>
              </div>
            </article>
          ))}
        </div>

        <div className="mt-6 flex items-center justify-between gap-4">
          <p className="text-sm text-muted-foreground">
            {isPaused ? 'Slider paused' : 'Discover our latest articles'}
          </p>

          <Link
            href="/blog"
            className="mtns-cta inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-sm font-semibold"
          >
            All Blogs <span aria-hidden="true">&#8594;</span>
          </Link>
        </div>

      </div>
    </section>
  );
}