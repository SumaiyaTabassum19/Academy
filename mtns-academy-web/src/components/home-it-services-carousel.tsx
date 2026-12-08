'use client';

import { useRef, type ReactNode } from 'react';
import type { ITService } from '@/lib/it-services';

const icons: Record<string, ReactNode> = {
  'website-development': <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 9h18M8 14h8M8 17h5" /></>,
  'web-application-development': <><rect x="3" y="3" width="18" height="18" rx="3" /><path d="M8 8h8M8 12h4M8 16h8" /></>,
  'ecommerce-development': <><path d="M3 4h2l2 11h11l2-8H6" /><circle cx="9" cy="19" r="1.5" /><circle cx="17" cy="19" r="1.5" /></>,
  'backend-api-development': <><ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0" /></>,
  'educational-software-lms': <><path d="m2 9 10-5 10 5-10 5L2 9Z" /><path d="M6 11v5c4 3 8 3 12 0v-5M22 9v6" /></>,
  'ui-ux-design': <><path d="m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z" /></>,
  'graphic-design-branding': <><circle cx="12" cy="12" r="9" /><path d="M8 15c2-1 3-4 4-6 2 3 3 5 5 6M8 9h.01M16 9h.01" /></>,
  'hosting-deployment-maintenance': <><rect x="3" y="4" width="18" height="7" rx="2" /><rect x="3" y="14" width="18" height="6" rx="2" /><path d="M7 7.5h.01M7 17h.01M11 7.5h6M11 17h6" /></>,
  'it-support-security': <><path d="M12 3 20 6v5c0 5-3.5 8-8 10-4.5-2-8-5-8-10V6l8-3Z" /><path d="m9 12 2 2 4-4" /></>,
  'seo-digital-solutions': <><circle cx="10.5" cy="10.5" r="6.5" /><path d="m16 16 5 5M7 13l2-3 2 1 3-4" /></>,
};

function ServiceIcon({ slug }: { slug: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"
      className="h-7 w-7" aria-hidden="true">
      {icons[slug] ?? <circle cx="12" cy="12" r="8" />}
    </svg>
  );
}

export function HomeITServicesCarousel({ services }: { services: ITService[] }) {
  const track = useRef<HTMLDivElement>(null);

  function scroll(direction: -1 | 1) {
    const element = track.current;
    if (!element) return;
    const card = element.querySelector<HTMLElement>('[data-it-card]');
    const step = (card?.getBoundingClientRect().width ?? element.clientWidth / 3) + 16;
    element.scrollBy({ left: direction * step, behavior: 'smooth' });
  }

  return (
    <div className="relative mt-8">
      <button type="button" onClick={() => scroll(-1)}
        aria-label="Previous IT services"
        className="absolute left-2 top-1/2 z-10 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full border border-border bg-card/95 text-foreground shadow-lg transition hover:border-primary hover:bg-primary hover:text-primary-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary">
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="m15 18-6-6 6-6" />
        </svg>
      </button>

      <button type="button" onClick={() => scroll(1)}
        aria-label="Next IT services"
        className="absolute right-2 top-1/2 z-10 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full border border-border bg-card/95 text-foreground shadow-lg transition hover:border-primary hover:bg-primary hover:text-primary-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary">
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="m9 18 6-6-6-6" />
        </svg>
      </button>

      <div ref={track}
        className="flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-smooth pb-3 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
        {services.map(service => (
          <article key={service.slug} data-it-card
            className="group relative flex min-w-full snap-start flex-col overflow-hidden rounded-2xl border border-border/70 bg-card p-6 shadow-sm transition-all duration-300 hover:-translate-y-1.5 hover:border-primary/40 hover:shadow-xl sm:min-w-[calc((100%-1rem)/2)] lg:min-w-[calc((100%-2rem)/3)]">
            <div className="flex items-center gap-4">
  <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-primary/10 text-primary ring-1 ring-primary/10 transition-all duration-300 group-hover:bg-primary group-hover:text-primary-foreground">
    <ServiceIcon slug={service.slug} />
  </div>
  <div className="min-w-0 flex-1">
    <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-primary">{service.category}</p>
    <h3 className="mt-1 text-lg font-bold leading-snug tracking-tight text-foreground">{service.title}</h3>
  </div>
</div>
<p className="mt-4 flex-1 text-sm leading-7 text-muted-foreground">{service.summary}</p>
            <a href={`/it-services/${service.slug}`}
              className="mtns-cta mt-6 inline-flex w-fit items-center rounded-lg px-4 py-2.5 text-sm font-bold transition-transform group-hover:translate-x-1">
              Explore service <span className="ml-2" aria-hidden="true">→</span>
            </a>
          </article>
        ))}
      </div>
    </div>
  );
}
