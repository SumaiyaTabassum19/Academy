'use client';

import Image from 'next/image';
import { useEffect, useState } from 'react';

const SLIDES = [
  {
    image: '/images/home-hero/Scholarship-1.png',
    alt: 'Scholarship opportunities at MTNS Academy',
    eyebrow: 'DISCOVER YOUR OPPORTUNITY',
    title: 'Your ambition deserves an opportunity.',
    description:
      'Explore scholarship opportunities, discover funding options and take a confident step towards your academic future.',
  },
  {
    image: '/images/home-hero/Scholarship-%202.jpeg',
    alt: 'Explore global education funding opportunities',
    eyebrow: 'BUILD YOUR FUTURE',
    title: 'Make your academic dreams possible.',
    description:
      'Discover funding opportunities that match your academic goals, qualifications and preferred destinations.',
  },
];

export default function ScholarshipHeroSlider() {
  const [active, setActive] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setActive((current) => (current + 1) % SLIDES.length);
    }, 5500);

    return () => window.clearInterval(timer);
  }, []);

  const slide = SLIDES[active];

  const previous = () => {
    setActive((current) => (current - 1 + SLIDES.length) % SLIDES.length);
  };

  const next = () => {
    setActive((current) => (current + 1) % SLIDES.length);
  };

  return (
    <section
      aria-label="Scholarship opportunities"
      className="relative left-1/2 isolate w-screen max-w-none -translate-x-1/2 min-h-[280px] overflow-hidden rounded-none bg-[#17251f] shadow-xl sm:min-h-[280px] lg:min-h-[360px]"
    >
      {SLIDES.map((item, index) => (
        <div
          key={item.image}
          className={`absolute inset-0 transition-opacity duration-1000 ${
            active === index ? 'opacity-100' : 'pointer-events-none opacity-0'
          }`}
          aria-hidden={active !== index}
        >
          <Image
            src={item.image}
            alt={item.alt}
            fill
            priority={index === 0}
            sizes="(max-width: 768px) 100vw, 1200px"
            className="object-cover object-center"
          />
        </div>
      ))}

      <div className="absolute inset-0 bg-gradient-to-r from-[#101c19]/90 via-[#14231e]/65 to-[#17251f]/15" />
      <div className="absolute inset-0 bg-gradient-to-t from-black/40 via-transparent to-black/10" />

      <div className="relative z-10 flex min-h-[280px] flex-col justify-center px-6 py-8 sm:min-h-[280px] sm:px-12 sm:py-9 lg:min-h-[360px] lg:px-16 lg:py-10">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-4 py-2 text-[10px] font-bold tracking-[0.2em] !text-white backdrop-blur-sm sm:text-xs">
            <span className="h-2 w-2 rounded-full bg-amber-300" />
            {slide.eyebrow}
          </span>

          <h1 className="mt-7 max-w-2xl text-4xl font-bold leading-[1.12] tracking-tight !text-white sm:text-5xl lg:text-6xl">
            {slide.title}
          </h1>

          <p className="mt-6 max-w-xl text-sm leading-7 !text-white/90 sm:text-base sm:leading-8">
            {slide.description}
          </p>

          <div className="mt-8 flex flex-wrap gap-3">
            <a
              href="#scholarship-list"
              className="inline-flex min-h-12 items-center justify-center rounded-xl bg-amber-400 px-6 py-3 text-sm font-bold text-[#29251b] shadow-lg transition hover:-translate-y-0.5 hover:bg-amber-300"
            >
              Explore Scholarships <span className="ml-2" aria-hidden="true">&#8594;</span>
            </a>
            <a
              href="#scholarship-filters"
              className="inline-flex min-h-12 items-center justify-center rounded-xl border border-white/45 bg-white/10 px-6 py-3 text-sm font-semibold !text-white backdrop-blur-sm transition hover:bg-white/20"
            >
              Find Your Match
            </a>
          </div>
        </div>

        <div className="mt-12 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2" aria-label={`Slide ${active + 1} of ${SLIDES.length}`}>
            {SLIDES.map((item, index) => (
              <button
                key={item.image}
                type="button"
                onClick={() => setActive(index)}
                aria-label={`Show slide ${index + 1}`}
                aria-current={active === index ? 'true' : undefined}
                className={`h-2 rounded-full transition-all ${
                  active === index ? 'w-9 bg-amber-300' : 'w-2 bg-white/55 hover:bg-white'
                }`}
              />
            ))}
          </div>

          <div className="flex gap-2">
            <button
              type="button"
              onClick={previous}
              aria-label="Previous slide"
              className="flex h-12 w-12 items-center justify-center rounded-full border border-white/50 bg-white/15 text-2xl font-semibold !text-white shadow-lg backdrop-blur-md transition duration-300 hover:scale-105 hover:bg-white/30 active:scale-95"
            >
              &#8592;
            </button>
            <button
              type="button"
              onClick={next}
              aria-label="Next slide"
              className="flex h-12 w-12 items-center justify-center rounded-full border border-white/50 bg-white/15 text-2xl font-semibold !text-white shadow-lg backdrop-blur-md transition duration-300 hover:scale-105 hover:bg-white/30 active:scale-95"
            >
              &#8594;
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}