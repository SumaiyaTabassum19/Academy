import type { Metadata } from 'next';

import { JsonLd } from '@/components/jsonld';
import { Breadcrumbs, Container } from '@/components/ui';
import CounselingBooking from '@/components/counseling-booking';
import { breadcrumbSchema } from '@/lib/schema';

export const metadata: Metadata = {
  title: 'Counselling | MTNS Academy',
  description:
    'Get personal guidance for admissions, subject selection, academic planning and studying abroad. Explore available counselling sessions and book online.',
  alternates: { canonical: '/counseling' },
};

export const dynamic = 'force-dynamic';

const TRAIL = [
  { name: 'Home', path: '/' },
  { name: 'Counselling', path: '/counseling' },
];

const FEATURES = [
  {
    number: '01',
    eyebrow: 'PLAN YOUR FUTURE',
    title: 'Admission Guidance',
    description:
      'Get practical direction on university applications, admission requirements and your next academic steps.',
    icon: '✦',
  },
  {
    number: '02',
    eyebrow: 'MAKE THE RIGHT CHOICE',
    title: 'Subject Selection',
    description:
      'Understand your options and make informed decisions about subjects and academic pathways.',
    icon: '◇',
  },
  {
    number: '03',
    eyebrow: 'THINK BEYOND BORDERS',
    title: 'Study Abroad Planning',
    description:
      'Discuss university choices, application preparation and planning for international education.',
    icon: '↗',
  },
];

const STEPS = [
  {
    number: '01',
    title: 'Explore available sessions',
    description:
      'Sign in and review available counselling slots, session formats and fees.',
  },
  {
    number: '02',
    title: 'Choose your preferred time',
    description:
      'Select a suitable slot and submit your counselling booking.',
  },
  {
    number: '03',
    title: 'Get personalised guidance',
    description:
      'Track your booking and follow its confirmation and payment status from your account.',
  },
];

export default function CounselingPage() {
  return (
    <Container className="py-7 sm:py-10">
      <Breadcrumbs trail={TRAIL} />

      <section className="relative mt-6 overflow-hidden rounded-[2rem] border border-[#eee5dc] bg-[#faf6f0] px-6 py-12 shadow-sm sm:px-10 sm:py-16 lg:px-14 lg:py-20">
        <div className="pointer-events-none absolute -right-20 -top-24 h-80 w-80 rounded-full bg-rose-200/50 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-36 left-1/3 h-80 w-80 rounded-full bg-emerald-100/70 blur-3xl" />

        <div className="relative z-10 grid items-center gap-12 lg:grid-cols-[1.35fr_0.65fr]">
          <div className="max-w-3xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-[#ead9ce] bg-white/80 px-4 py-2 text-[11px] font-bold tracking-[0.18em] text-[#98664f] shadow-sm">
              <span className="h-2 w-2 rounded-full bg-rose-400" />
              PERSONAL ACADEMIC GUIDANCE
            </span>

            <h1 className="mt-7 text-4xl font-bold leading-[1.12] tracking-tight text-[#292b28] sm:text-5xl lg:text-[3.65rem]">
              Your future deserves
              <span className="mt-2 block font-serif font-medium italic text-[#a56d61]">
                a thoughtful direction.
              </span>
            </h1>

            <p className="mt-6 max-w-2xl text-base leading-8 text-[#716c65] sm:text-lg">
              Every academic journey is different. Get one-to-one guidance
              tailored to your goals, from admission planning and subject
              selection to studying abroad.
            </p>

            <div className="mt-9 flex flex-wrap gap-3">
              <a
                href="#available-slots"
                className="inline-flex min-h-12 items-center justify-center rounded-xl bg-[#a96f63] px-6 py-3 text-sm font-bold text-white shadow-md shadow-rose-900/10 transition duration-200 hover:-translate-y-0.5 hover:bg-[#925c52] hover:shadow-lg"
              >
                Explore available slots
                <span className="ml-2" aria-hidden="true">→</span>
              </a>
              <a
                href="/about"
                className="inline-flex min-h-12 items-center justify-center rounded-xl border border-[#ded2c7] bg-white/70 px-6 py-3 text-sm font-semibold text-[#49463f] transition hover:border-[#b99585] hover:bg-white"
              >
                About MTNS Academy
              </a>
            </div>

            <div className="mt-10 flex flex-wrap gap-x-7 gap-y-3 border-t border-[#e8ded4] pt-6 text-sm font-medium text-[#777067]">
              <span className="inline-flex items-center gap-2">
                <span className="text-[#a56d61]">✦</span>
                One-to-one sessions
              </span>
              <span className="inline-flex items-center gap-2">
                <span className="text-[#a56d61]">✦</span>
                Flexible time slots
              </span>
              <span className="inline-flex items-center gap-2">
                <span className="text-[#a56d61]">✦</span>
                Online and offline options
              </span>
            </div>
          </div>

          <div className="relative mx-auto w-full max-w-sm">
            <div className="absolute -right-4 -top-4 h-24 w-24 rounded-full border border-[#e8cfc3]" />
            <div className="absolute -bottom-5 -left-5 h-28 w-28 rounded-full bg-[#e9eee5]" />

            <div className="relative rounded-[1.75rem] border border-white bg-white/90 p-7 shadow-[0_20px_60px_-25px_rgba(91,68,52,0.22)] backdrop-blur-sm">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#f5e9e3] text-2xl text-[#a56d61]">
                ✧
              </div>
              <p className="mt-7 text-xs font-bold tracking-[0.18em] text-[#a56d61]">
                YOUR JOURNEY STARTS HERE
              </p>
              <h2 className="mt-3 text-2xl font-bold leading-snug text-[#302e2a]">
                Clarity today.
                <span className="block font-serif font-medium italic text-[#a56d61]">
                  Confidence tomorrow.
                </span>
              </h2>
              <p className="mt-4 text-sm leading-7 text-[#777067]">
                Take the next step with a focused conversation about your
                ambitions, opportunities and academic goals.
              </p>
              <div className="mt-7 rounded-2xl bg-[#f8f5ef] p-4">
                <p className="text-xs font-semibold tracking-wide text-[#8a8176]">
                  A MORE PERSONAL APPROACH
                </p>
                <p className="mt-2 text-sm font-semibold text-[#48443e]">
                  Your goals. Your questions. Your way forward.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="py-14 sm:py-20">
        <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
          <div className="max-w-2xl">
            <p className="text-xs font-bold tracking-[0.2em] text-[#a56d61]">
              HOW WE CAN HELP
            </p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
              Guidance for your next academic step
            </h2>
            <p className="mt-4 max-w-xl leading-7 text-muted-foreground">
              Make important academic decisions with clarity, confidence and
              personalised guidance.
            </p>
          </div>
          <span className="hidden text-sm font-medium text-muted-foreground sm:block">
            Thoughtful guidance, meaningful progress.
          </span>
        </div>

        <div className="mt-9 grid gap-5 md:grid-cols-3">
          {FEATURES.map((feature) => (
            <article
              key={feature.number}
              className="group relative overflow-hidden rounded-2xl border border-[#eee7df] bg-white p-7 shadow-sm transition duration-300 hover:-translate-y-1 hover:border-[#dfc8bb] hover:shadow-[0_18px_40px_-24px_rgba(91,68,52,0.3)]"
            >
              <div className="flex items-center justify-between">
                <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#f7eee8] text-xl text-[#a56d61] transition group-hover:bg-[#a56d61] group-hover:text-white">
                  {feature.icon}
                </span>
                <span className="text-sm font-bold tracking-widest text-[#c4b5a8]">
                  {feature.number}
                </span>
              </div>
              <p className="mt-7 text-[10px] font-bold tracking-[0.17em] text-[#a56d61]">
                {feature.eyebrow}
              </p>
              <h3 className="mt-2 text-xl font-bold text-foreground">
                {feature.title}
              </h3>
              <p className="mt-3 text-sm leading-7 text-muted-foreground">
                {feature.description}
              </p>
              <div className="mt-6 h-px w-12 bg-[#d9b8a8] transition-all duration-300 group-hover:w-20" />
            </article>
          ))}
        </div>
      </section>

      <section className="relative overflow-hidden rounded-[2rem] border border-[#e9e4db] bg-[#f8f7f2] px-6 py-10 sm:px-10 sm:py-14">
        <div className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-[#e8eee4] blur-3xl" />
        <div className="relative">
          <p className="text-xs font-bold tracking-[0.2em] text-[#a56d61]">
            SIMPLE BOOKING PROCESS
          </p>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Three steps towards clarity
          </h2>
          <p className="mt-3 max-w-xl text-sm leading-7 text-muted-foreground">
            Booking a counselling session is simple. Choose a suitable time
            and let us help you plan what comes next.
          </p>

          <div className="mt-10 grid gap-8 md:grid-cols-3">
            {STEPS.map((step, index) => (
              <div key={step.number} className="relative flex gap-4">
                <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-[#e7d7ca] bg-white text-sm font-bold text-[#a56d61] shadow-sm">
                  {step.number}
                </span>
                <div>
                  <h3 className="font-bold text-foreground">{step.title}</h3>
                  <p className="mt-2 text-sm leading-7 text-muted-foreground">
                    {step.description}
                  </p>
                </div>
                {index < 2 && (
                  <div className="absolute -right-4 top-5 hidden h-px w-5 bg-[#d9c9bb] md:block" />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      <CounselingBooking />

      <JsonLd data={breadcrumbSchema(TRAIL)} />
    </Container>
  );
}