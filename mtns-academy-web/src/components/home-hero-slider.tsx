'use client';

import { useEffect, useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';

const slides = [
  {
    eyebrow: 'TECHNOLOGY | DIGITAL SOLUTIONS',
    title: 'Turn Your Ideas Into',
    highlight: 'Digital Solutions.',
    description: 'Build your digital presence with professional websites, web applications and custom software solutions designed around your business needs.',
    primaryLabel: 'Explore IT Services',
    primaryHref: '/it-services',
    secondaryLabel: 'Contact MTNS',
    secondaryHref: '/about',
    image: '/images/home-slider/IT Service.jpeg',
    imageAlt: 'MTNS Academy IT services and digital solutions',
  },
  {
    eyebrow: 'RESEARCH | KNOWLEDGE | DISCOVERY',
    title: 'Make Your Research',
    highlight: 'Stronger and Clearer.',
    description: 'Move forward with academic research guidance, thesis support, data analysis and practical assistance throughout your research journey.',
    primaryLabel: 'Explore R&D Services',
    primaryHref: '/rd-services',
    secondaryLabel: 'Learn About Us',
    secondaryHref: '/about',
    image: '/images/home-slider/Research & Development.jpg',
    imageAlt: 'MTNS Academy research and development services',
  },
  {
    eyebrow: 'LEARN | PRACTICE | GROW',
    title: 'Build Skills That',
    highlight: 'Move You Forward.',
    description: 'Develop practical, career-focused skills through structured courses designed to help you learn, practice and grow with confidence.',
    primaryLabel: 'Explore Courses',
    primaryHref: '/courses',
    secondaryLabel: 'Create Your Account',
    secondaryHref: '/register',
    image: '/images/home-slider/Course.jpg',
    imageAlt: 'MTNS Academy professional courses',
  },
  {
    eyebrow: 'OPPORTUNITY | ACHIEVEMENT | FUTURE',
    title: 'Make Education',
    highlight: 'More Accessible.',
    description: 'Discover scholarship opportunities and take the next step towards your academic goals with the support of MTNS Academy.',
    primaryLabel: 'Explore Scholarships',
    primaryHref: '/scholarships',
    secondaryLabel: 'My Applications',
    secondaryHref: '/my-scholarship-applications',
    image: '/images/home-slider/Scholarship.jpg',
    imageAlt: 'MTNS Academy scholarship opportunities',
  },
  {
    eyebrow: 'GUIDANCE | SUPPORT | PROGRESS',
    title: 'Find Direction For',
    highlight: 'Your Next Step.',
    description: 'Get academic and career guidance to make informed decisions, identify opportunities and plan your future with confidence.',
    primaryLabel: 'Explore Counseling',
    primaryHref: '/counseling',
    secondaryLabel: 'Explore GuidanceHub',
    secondaryHref: '/guidancehub',
    image: '/images/home-slider/Counseling.jpg',
    imageAlt: 'MTNS Academy academic and career counseling',
  },
  {
    eyebrow: 'BUSINESS | STRATEGY | GROWTH',
    title: 'Move Your Business',
    highlight: 'Towards Growth.',
    description: 'Get professional consultancy and practical direction to evaluate opportunities, solve challenges and make better business decisions.',
    primaryLabel: 'Explore Consultancy',
    primaryHref: '/consultancy',
    secondaryLabel: 'Contact MTNS',
    secondaryHref: '/about',
    image: '/images/home-slider/Consultancy.jpg',
    imageAlt: 'MTNS Academy business consultancy',
  },
];

export function HomeHeroSlider() {
  const [activeIndex, setActiveIndex] = useState(0);
  const [isPaused, setIsPaused] = useState(false);

  useEffect(() => {
    if (
      isPaused ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      return;
    }

    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') {
        setActiveIndex(current => (current + 1) % slides.length);
      }
    }, 1000);

    return () => window.clearInterval(timer);
  }, [isPaused]);

  const previous = () => {
    setActiveIndex(current => (current - 1 + slides.length) % slides.length);
  };

  const next = () => {
    setActiveIndex(current => (current + 1) % slides.length);
  };

  return (
    <section
      aria-label="MTNS Academy highlights"
      className="relative isolate w-full overflow-hidden bg-slate-950"
    >
      <div
        className="relative min-h-[440px] sm:min-h-[480px] lg:min-h-[550px]"
        onMouseEnter={() => setIsPaused(true)}
        onMouseLeave={() => setIsPaused(false)}
      >
        {slides.map((slide, index) => {
          const active = index === activeIndex;

          return (
            <div
              key={slide.image}
              aria-hidden={!active}
              inert={!active}
              className={`absolute inset-0 transition-opacity duration-700 ease-in-out ${
                active
                  ? 'z-10 opacity-100'
                  : 'pointer-events-none z-0 opacity-0'
              }`}
            >
              <Image
                src={slide.image}
                alt={slide.imageAlt}
                fill
                priority={index === 0}
                quality={90}
                sizes="100vw"
                className="object-cover object-[center_45%]"
              />

              <div className="absolute inset-0 bg-gradient-to-r from-slate-950/90 via-slate-950/65 to-slate-950/10" />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-950/70 via-transparent to-slate-950/10" />

              <div className="relative z-10 mx-auto flex min-h-[440px] max-w-7xl items-center px-5 pb-20 pt-12 sm:min-h-[480px] sm:px-8 lg:min-h-[550px] lg:px-10">
                <div className="w-full max-w-2xl text-white">
                  <p className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-4 py-2 text-xs font-bold tracking-[0.12em] text-white backdrop-blur-md sm:text-sm">
                    <span className="h-2 w-2 rounded-full bg-primary" />
                    {slide.eyebrow}
                  </p>

                  <h1 className="mt-4 break-words text-3xl font-bold leading-[1.12] tracking-tight !text-white sm:text-4xl lg:text-5xl">
                    {slide.title}
                    <span className="mt-2 block text-white">
                      {slide.highlight}
                    </span>
                  </h1>

                  <p className="mt-4 max-w-xl text-sm leading-7 text-white/85 sm:text-lg sm:leading-8">
                    {slide.description}
                  </p>

                  <div className="mt-6 flex flex-wrap items-center gap-3">
                    <Link
                      href={slide.primaryHref}
                      className="mtns-cta inline-flex min-h-12 items-center justify-center gap-2 rounded-lg px-6 py-3 text-sm font-bold"
                    >
                      {slide.primaryLabel}
                      <span aria-hidden="true">&rarr;</span>
                    </Link>

                    <Link
                      href={slide.secondaryHref}
                      className="inline-flex min-h-12 items-center justify-center rounded-lg border border-white/60 bg-white/10 px-6 py-3 text-sm font-semibold text-white backdrop-blur-sm transition-colors hover:bg-white/20"
                    >
                      {slide.secondaryLabel}
                    </Link>
                  </div>

                  <p className="mt-8 text-xs font-semibold tracking-[0.16em] text-white/65">
                    MTNS ACADEMY <span className="mx-2">|</span>
                    LEARN. BUILD. GROW.
                  </p>
                </div>
              </div>
            </div>
          );
        })}

        <div className="absolute bottom-6 left-5 right-5 z-20 mx-auto flex max-w-7xl items-center justify-between gap-3 sm:left-8 sm:right-8 lg:left-10 lg:right-10">
          <div className="flex items-center gap-2" aria-label="Choose slide">
            {slides.map((slide, index) => (
              <button
                key={slide.image}
                type="button"
                aria-label={`Go to slide ${index + 1}`}
                aria-current={index === activeIndex ? 'true' : undefined}
                onClick={() => setActiveIndex(index)}
                className={`h-2.5 rounded-full transition-all duration-300 ${
                  index === activeIndex
                    ? 'w-8 bg-white'
                    : 'w-2.5 bg-white/40 hover:bg-white/80'
                }`}
              />
            ))}
            <span className="ml-2 text-xs font-semibold tabular-nums text-white/80">
              {String(activeIndex + 1).padStart(2, '0')} / 06
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={previous}
              aria-label="Previous slide"
              className="flex h-10 w-10 items-center justify-center rounded-full border border-white/40 bg-white/10 text-xl text-white backdrop-blur-sm transition-colors hover:bg-white/25"
            >
              &larr;
            </button>
            <button
              type="button"
              onClick={next}
              aria-label="Next slide"
              className="flex h-10 w-10 items-center justify-center rounded-full border border-white/40 bg-white/10 text-xl text-white backdrop-blur-sm transition-colors hover:bg-white/25"
            >
              &rarr;
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}