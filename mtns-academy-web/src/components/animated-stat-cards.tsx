'use client';

import { useEffect, useState } from 'react';

type StatIcon =
  | 'it-service'
  | 'rd-service'
  | 'course'
  | 'scholarship'
  | 'enrolled'
  | 'blog'
  | 'it-people'
  | 'rd-people';

type Stat = {
  label: string;
  value: number;
  icon: StatIcon;
};

function CounterIcon({ name }: { name: StatIcon }) {
  const common = {
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 1.8,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
  };

  return (
    <svg
      viewBox="0 0 24 24"
      className="h-10 w-10 sm:h-11 sm:w-11"
      aria-hidden="true"
      {...common}
    >
      {name === 'it-service' && (
        <>
          <rect x="3" y="4" width="18" height="13" rx="2" />
          <path d="M8 21h8M12 17v4M8 9h8M8 13h5" />
        </>
      )}
      {name === 'rd-service' && (
        <>
          <path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3" />
          <path d="M8 15h8M10 12h4" />
        </>
      )}
      {name === 'course' && (
        <>
          <path d="M12 7v14M12 7C9 4 5 4 3 5v14c3-1 6-1 9 2M12 7c3-3 7-3 9-2v14c-3-1-6-1-9 2" />
        </>
      )}
      {name === 'scholarship' && (
        <>
          <path d="m2 9 10-5 10 5-10 5L2 9Z" />
          <path d="M6 11v5c4 3 8 3 12 0v-5M22 9v6" />
        </>
      )}
      {name === 'enrolled' && (
        <>
          <path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
          <circle cx="10" cy="7" r="4" />
          <path d="M20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
        </>
      )}
      {name === 'blog' && (
        <>
          <path d="M4 3h16v18H4zM8 7h8M8 11h8M8 15h5" />
          <path d="M4 6H2v15h16v-3" />
        </>
      )}
      {name === 'it-people' && (
        <>
          <rect x="3" y="4" width="18" height="13" rx="2" />
          <path d="M8 21h8M12 17v4m-3-8 2 2 4-4" />
        </>
      )}
      {name === 'rd-people' && (
        <>
          <path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3" />
          <path d="M8 15h8m-5-3 1 1 2-2" />
        </>
      )}
    </svg>
  );
}

function AnimatedNumber({ value }: { value: number }) {
  const [count, setCount] = useState(0);

  useEffect(() => {
    const target = Math.max(0, Math.floor(value));

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setCount(target);
      return;
    }

    const duration = 1600;
    const start = performance.now();
    let frame = 0;

    setCount(0);

    const animate = (now: number) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 4);

      setCount(Math.round(target * eased));

      if (progress < 1) {
        frame = requestAnimationFrame(animate);
      }
    };

    frame = requestAnimationFrame(animate);

    return () => cancelAnimationFrame(frame);
  }, [value]);

  return <>{count.toLocaleString('en-US')}</>;
}

export function AnimatedStatCards({ stats }: { stats: Stat[] }) {
  return (
    <div className="grid grid-cols-2 gap-2.5 sm:gap-3 lg:grid-cols-4">
      {stats.map((stat) => (
        <div
          key={stat.label}
          className="flex min-h-[100px] flex-col justify-center rounded-xl border border-border/70 bg-card/70 p-3 shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md sm:min-h-[112px] sm:p-4"
        >
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary sm:h-10 sm:w-10">
              <div className="scale-[0.65]">
                <CounterIcon name={stat.icon} />
              </div>
            </div>
            <p className="whitespace-nowrap text-2xl font-extrabold leading-none tracking-tight text-foreground sm:text-3xl">
              <AnimatedNumber value={stat.value} />
              <span className="ml-0.5 text-base font-bold text-primary sm:text-lg">+</span>
            </p>
          </div>
          <p className="mt-2 text-xs font-medium leading-snug text-muted-foreground sm:text-sm">
            {stat.label}
          </p>
        </div>
      ))}
    </div>
  );
}