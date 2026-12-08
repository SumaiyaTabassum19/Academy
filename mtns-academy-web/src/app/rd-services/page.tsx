import type { Metadata } from "next";
import Link from "next/link";
import { rdProjectProcess, rdServiceCategories } from "@/lib/rd-services";
import { getRDServiceCatalog } from "@/lib/service-catalog";

export const metadata: Metadata = {
  title: "Research & Development Services | MTNS Academy",
  description:
    "Explore MTNS Academy research and development services: thesis and dissertation guidance, research proposals, literature reviews, data analysis, publication support and technology R&D.",
};

const audiences = [
  {
    title: "Students & Researchers",
    description:
      "Research planning, thesis guidance, methodology, data analysis, manuscript development and viva preparation.",
    icon: "01",
  },
  {
    title: "Universities & Academic Teams",
    description:
      "Research support, structured literature reviews, analytical workflows, technical projects and academic training.",
    icon: "02",
  },
  {
    title: "Businesses & Startups",
    description:
      "Technical feasibility, product discovery, software prototypes, data-driven studies and applied innovation.",
    icon: "03",
  },
  {
    title: "Institutions & Organizations",
    description:
      "Research planning, survey design, evidence synthesis, data interpretation and project evaluation.",
    icon: "04",
  },
];

const researchStages = [
  ["01", "Topic & research gap", "Refine the topic, define the problem and identify a meaningful research gap."],
  ["02", "Proposal & objectives", "Develop research questions, objectives, scope and a feasible research plan."],
  ["03", "Literature review", "Discover, organize and synthesize relevant academic evidence."],
  ["04", "Methodology", "Choose the research design, sampling strategy, instruments and analysis methods."],
  ["05", "Data & analysis", "Prepare available data, conduct appropriate analysis and interpret findings."],
  ["06", "Writing & publication", "Organize results, improve manuscript quality and review submission readiness."],
  ["07", "Corrections & viva", "Plan revisions, respond to feedback and prepare to communicate the research."],
];

const faqs = [
  {
    question: "Does MTNS provide thesis and dissertation support?",
    answer:
      "Yes. Support can include topic refinement, proposal planning, literature review methods, methodology guidance, data analysis, editing, formatting, correction planning and viva preparation. The researcher remains the author and owner of the submitted work.",
  },
  {
    question: "Can I request only data analysis or proofreading?",
    answer:
      "Yes. You can submit a request for a specific service rather than a complete research project. Share your objectives, available materials and expected deliverables in the request form.",
  },
  {
    question: "Do you support systematic literature reviews?",
    answer:
      "We provide methodological guidance for structured reviews, including review questions, search strategies, screening criteria, evidence extraction and synthesis. PRISMA 2020 guidance can be used where appropriate.",
  },
  {
    question: "Can you guarantee journal publication or thesis approval?",
    answer:
      "No. Publication, acceptance, grades and academic approval depend on independent editorial and institutional decisions. We focus on transparent guidance, research quality and submission readiness.",
  },
  {
    question: "How do I receive a quotation?",
    answer:
      "Submit your requirements through the request form. After reviewing the scope, we can provide a proposed set of deliverables, timeline and quotation for your consideration.",
  },
  {
    question: "Will my research information be treated confidentially?",
    answer:
      "Project information should be shared only when relevant to the requested service. We aim to handle submitted materials responsibly and discuss the project scope and communication expectations before work begins.",
  },
];

function SectionTitle({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div className="mx-auto mb-12 max-w-3xl text-center">
      <p className="mb-3 text-sm font-semibold uppercase tracking-[0.2em] text-primary">
        {eyebrow}
      </p>
      <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
        {title}
      </h2>
      <p className="mt-4 text-base leading-7 text-muted-foreground sm:text-lg">
        {description}
      </p>
    </div>
  );
}

export default async function RDServicesPage({
  searchParams,
}: {
  searchParams: Promise<{ category?: string }>;
}) {
  const params = await searchParams;
  const rdServices = await getRDServiceCatalog();
  const categories = Array.from(new Set(rdServices.map(item => item.category))).map(title => ({
    title,
    description: rdServiceCategories.find(item => item.title === title)?.description ?? "Explore our  services and support options.",
  }));
  const selectedCategory = categories.find(
    (category) => category.title === params.category,
  );
  const visibleCategories = selectedCategory
    ? [selectedCategory]
    : categories;
  return (
    <main className="overflow-hidden">

      <section className="relative isolate border-b border-border bg-gradient-to-br from-primary/10 via-background to-background">
        <div className="absolute -right-40 -top-40 -z-10 h-96 w-96 rounded-full bg-primary/10 blur-3xl" />
        <div className="absolute -bottom-40 -left-40 -z-10 h-96 w-96 rounded-full bg-[var(--palette-rose)]/20 blur-3xl" />

        <div className="mx-auto grid max-w-7xl gap-12 px-4 py-20 sm:px-6 sm:py-28 lg:grid-cols-[1.15fr_0.85fr] lg:items-center lg:px-8">
          <div>
            <div className="flex flex-wrap items-center gap-3">
              <span className="inline-flex rounded-full border border-primary/20 bg-primary/10 px-4 py-2 text-xs font-bold uppercase tracking-[0.18em] text-primary">
                MTNS Research & Development
              </span>
              <Link
                href="/"
                className="inline-flex items-center gap-2 rounded-full border border-border bg-background px-5 py-2 text-xs font-bold text-foreground shadow-sm transition hover:border-primary hover:bg-primary hover:text-primary-foreground"
              >
                <span aria-hidden="true">←</span>
                Home
              </Link>
            </div>
            <h1 className="mt-7 max-w-3xl text-4xl font-extrabold leading-[1.12] tracking-tight text-foreground sm:text-5xl lg:text-6xl">
              Turn research questions into{" "}
              <span className="text-primary">meaningful outcomes.</span>
            </h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-muted-foreground">
              From thesis and dissertation guidance to data analysis,
              publication support and technology development, get structured
              research support for every important stage of your project.
            </p>

            <div className="mt-9 flex flex-col gap-3 sm:flex-row">
              <Link
                href="/rd-services/request"
                className="mtns-service-cta mtns-cta inline-flex items-center justify-center rounded-xl px-7 py-4 text-sm font-bold shadow-lg shadow-primary/20 transition hover:-translate-y-0.5 hover:shadow-xl"
              >
                Request a Research Consultation
                <span className="ml-2" aria-hidden="true">→</span>
              </Link>
            </div>

            <div className="mt-9 flex flex-wrap gap-x-6 gap-y-3 text-sm text-muted-foreground">
              <span>✓ Research-focused guidance</span>
              <span>✓ Clear project scope</span>
              <span>✓ Stage-based collaboration</span>
            </div>
          </div>

          <div className="relative">
            <div className="rounded-3xl border border-border bg-card p-6 shadow-2xl shadow-primary/10 sm:p-8">
              <div className="flex items-center justify-between border-b border-border pb-5">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
                    Research journey
                  </p>
                  <h2 className="mt-1 text-xl font-bold text-foreground">
                    From idea to impact
                  </h2>
                </div>
                <span className="rounded-xl bg-primary/10 px-3 py-2 text-sm font-bold text-primary">
                  R&D
                </span>
              </div>
              <div className="mt-6 space-y-4">
                {[
                  ["Research question", "Define the problem and direction"],
                  ["Research design", "Build a practical methodology"],
                  ["Evidence & analysis", "Work with sources and data"],
                  ["Research output", "Present findings with clarity"],
                ].map(([title, description], index) => (
                  <div key={title} className="flex items-center gap-4">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-sm font-bold text-primary">
                      0{index + 1}
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="font-semibold text-foreground">{title}</p>
                      <p className="mt-1 text-sm text-muted-foreground">
                        {description}
                      </p>
                    </div>
                    <span className="text-primary" aria-hidden="true">↗</span>
                  </div>
                ))}
              </div>
              <div className="mt-7 rounded-2xl bg-muted/70 p-4">
                <p className="text-sm font-semibold text-foreground">
                  A clear process. A defined scope. Responsible research.
                </p>
                <p className="mt-1 text-sm leading-6 text-muted-foreground">
                  Every project starts with understanding your actual
                  requirements.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <SectionTitle
          eyebrow="Who we support"
          title="Research support for different goals"
          description="Whether you are planning a thesis, preparing a manuscript or validating a technical idea, start with the support that matches your project."
        />
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {audiences.map((item) => (
            <div
              key={item.title}
              className="rounded-2xl border border-border bg-card p-6 transition hover:-translate-y-1 hover:border-primary/40 hover:shadow-lg"
            >
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-sm font-bold text-primary">
                {item.icon}
              </span>
              <h3 className="mt-5 text-lg font-bold text-foreground">
                {item.title}
              </h3>
              <p className="mt-3 text-sm leading-7 text-muted-foreground">
                {item.description}
              </p>
            </div>
          ))}
        </div>
      </section>

      <section id="services" className="scroll-mt-20 bg-muted/40 py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionTitle
            eyebrow="Our services"
            title="Explore our research & development services"
            description="Choose a focused service or combine multiple areas of support. Each request is reviewed according to its scope, requirements and expected outcomes."
          />

          <nav
            aria-label="Research service categories"
            className="mb-10 flex flex-wrap justify-center gap-2"
          >
            {categories.map((category, index) => (
              <a
                key={category.title}
                href={`/rd-services?category=${encodeURIComponent(category.title)}`}
                className="rounded-full border border-border bg-background px-4 py-2 text-sm font-semibold text-muted-foreground transition hover:border-primary/40 hover:text-primary"
              >
                {category.title}
              </a>
            ))}
          </nav>

          <div className="space-y-14">
            {visibleCategories.map((category, categoryIndex) => {
              const services = rdServices.filter(
                (service) => service.category === category.title,
              );

              return (
                <div
                  key={category.title}
                  id={`service-category-${categoryIndex}`}
                  className="scroll-mt-24"
                >
                  <div className="mb-6 flex flex-col gap-2 border-b border-border pb-5 sm:flex-row sm:items-end sm:justify-between">
                    <div>
                      <p className="text-xs font-bold uppercase tracking-[0.18em] text-primary">
                        Service category {String(categoryIndex + 1).padStart(2, "0")}
                      </p>
                      <h3 className="mt-2 text-2xl font-bold text-foreground">
                        {category.title}
                      </h3>
                    </div>
                    <p className="max-w-xl text-sm leading-6 text-muted-foreground">
                      {category.description}
                    </p>
                  </div>

                  <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
                    {services.map((service) => (
                      <article
                        key={service.slug}
                        className="group flex h-full flex-col rounded-2xl border border-border bg-card p-6 transition duration-300 hover:-translate-y-1 hover:border-primary/40 hover:shadow-xl"
                      >
                        {service.imageUrl ? (
                          <img src={service.imageUrl} alt={service.title} className="mb-5 h-44 w-full rounded-xl object-cover" />
                        ) : null}                        <div className="flex items-start justify-between gap-3">
                          <span className="rounded-full bg-primary/10 px-3 py-1.5 text-xs font-bold text-primary">
                            {service.shortTitle}
                          </span>
                          <span className="text-xl text-primary transition group-hover:translate-x-1">
                            ↗
                          </span>
                        </div>

                        <h4 className="mt-5 text-xl font-bold leading-snug text-foreground">
                          {service.title}
                        </h4>
                        <p className="mt-3 text-sm font-medium leading-6 text-muted-foreground">
                          {service.summary}
                        </p>
                        <p className="mt-3 text-sm leading-7 text-muted-foreground">
                          {service.description}
                        </p>
                        {service.price ? <p className="mt-3 text-sm font-semibold text-primary">Starting at ৳{service.price}</p> : null}
                        <div className="mt-6">
                          <p className="text-xs font-bold uppercase tracking-wider text-foreground">
                            Typical deliverables
                          </p>
                          <ul className="mt-3 space-y-2">
                            {service.deliverables.slice(0, 4).map((item) => (
                              <li
                                key={item}
                                className="flex gap-2 text-sm leading-6 text-muted-foreground"
                              >
                                <span className="mt-0.5 text-primary" aria-hidden="true">✓</span>
                                <span>{item}</span>
                              </li>
                            ))}
                          </ul>
                        </div>

                        <div className="mt-6 border-t border-border pt-5">
                          <p className="text-xs font-bold uppercase tracking-wider text-foreground">
                            Relevant methods & tools
                          </p>
                          <div className="mt-3 flex flex-wrap gap-2">
                            {service.technologies.map((technology) => (
                              <span
                                key={technology}
                                className="rounded-lg bg-muted px-2.5 py-1.5 text-xs text-muted-foreground"
                              >
                                {technology}
                              </span>
                            ))}
                          </div>
                        </div>

                        <div className="mt-auto pt-7">
                          <Link
                            href={`/rd-services/request?service=${service.slug}`}
                            className="inline-flex w-full items-center justify-center rounded-xl border border-primary/30 px-4 py-3 text-sm font-bold text-primary transition hover:bg-primary hover:text-primary-foreground"
                          >
                            Request This Service
                            <span className="ml-2" aria-hidden="true">→</span>
                          </Link>
                        </div>
                      </article>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <SectionTitle
          eyebrow="Thesis & dissertation roadmap"
          title="Support across the research lifecycle"
          description="Research is a connected process. We help you understand the next step and the work required at each stage."
        />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {researchStages.map(([step, title, description]) => (
            <div
              key={step}
              className="rounded-2xl border border-border bg-card p-6"
            >
              <span className="text-sm font-extrabold tracking-widest text-primary">
                {step}
              </span>
              <h3 className="mt-3 text-lg font-bold text-foreground">{title}</h3>
              <p className="mt-2 text-sm leading-7 text-muted-foreground">
                {description}
              </p>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-muted/40 py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionTitle
            eyebrow="How it works"
            title="A transparent process from request to delivery"
            description="We begin by understanding the project. Scope, deliverables, timeline and quotation are discussed before work starts."
          />

          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {rdProjectProcess.map((item) => (
              <div
                key={item.step}
                className="relative rounded-2xl border border-border bg-card p-6"
              >
                <span className="text-3xl font-extrabold text-primary/70">
                  {item.step}
                </span>
                <h3 className="mt-4 text-lg font-bold text-foreground">
                  {item.title}
                </h3>
                <p className="mt-3 text-sm leading-7 text-muted-foreground">
                  {item.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="grid gap-8 lg:grid-cols-2">
          <div className="rounded-3xl border border-border bg-card p-7 sm:p-9">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-primary">
              Academic integrity
            </p>
            <h2 className="mt-4 text-2xl font-bold text-foreground sm:text-3xl">
              Responsible research comes first.
            </h2>
            <p className="mt-4 text-sm leading-7 text-muted-foreground">
              Our approach is built around learning, research quality and
              transparent collaboration. We provide guidance, technical
              support, analysis explanation, editing and feedback while
              respecting the researcher's authorship and institutional rules.
            </p>
            <ul className="mt-6 space-y-3 text-sm text-muted-foreground">
              {[
                "No fabricated data, sources or research findings.",
                "No ghostwriting or misrepresentation of authorship.",
                "No guaranteed grades, approval or publication acceptance.",
                "Clear scope and deliverables before project work begins.",
              ].map((item) => (
                <li key={item} className="flex gap-3">
                  <span className="font-bold text-primary" aria-hidden="true">✓</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-3xl border border-primary/20 bg-primary/5 p-7 sm:p-9">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-primary">
              Project confidentiality
            </p>
            <h2 className="mt-4 text-2xl font-bold text-foreground sm:text-3xl">
              Your project deserves careful handling.
            </h2>
            <p className="mt-4 text-sm leading-7 text-muted-foreground">
              Share only the information needed to explain your requirements.
              Before collaboration begins, the project scope, expected
              materials and communication process can be discussed clearly.
            </p>
            <div className="mt-7 rounded-2xl border border-primary/15 bg-background/80 p-5">
              <p className="font-semibold text-foreground">
                Not sure which service you need?
              </p>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">
                Submit your research idea and current challenges. We can review
                the requirements and help identify a suitable starting point.
              </p>
              <Link
                href="/rd-services/request"
                className="mt-5 inline-flex items-center font-bold text-primary hover:underline"
              >
                Discuss your project <span className="ml-2">→</span>
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section className="bg-muted/40 py-20">
        <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8">
          <SectionTitle
            eyebrow="Frequently asked questions"
            title="Before you submit a request"
            description="A few practical details about research support, project scope and collaboration."
          />

          <div className="space-y-3">
            {faqs.map((faq) => (
              <details
                key={faq.question}
                className="group rounded-2xl border border-border bg-card p-5 open:border-primary/30"
              >
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-semibold text-foreground">
                  <span>{faq.question}</span>
                  <span className="text-xl text-primary transition group-open:rotate-45">
                    +
                  </span>
                </summary>
                <p className="mt-4 border-t border-border pt-4 text-sm leading-7 text-muted-foreground">
                  {faq.answer}
                </p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <section className="px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-5xl overflow-hidden rounded-3xl bg-primary px-7 py-12 text-center text-primary-foreground shadow-xl sm:px-12 sm:py-16">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-primary-foreground/75">
            Start your research journey
          </p>
          <h2 className="mx-auto mt-4 max-w-3xl text-3xl font-extrabold tracking-tight sm:text-4xl">
            Have a research idea or a project that needs expert direction?
          </h2>
          <p className="mx-auto mt-5 max-w-2xl text-sm leading-7 text-primary-foreground/80 sm:text-base">
            Tell us what you are working on. We will review your requirements
            and discuss a suitable scope, timeline and quotation.
          </p>
          <Link
            href="/rd-services/request"
            className="mtns-service-cta mtns-cta mt-8 inline-flex items-center justify-center rounded-xl px-7 py-4 text-sm font-bold transition hover:-translate-y-0.5 hover:shadow-lg"
          >
            Submit Your Research Request
            <span className="ml-2" aria-hidden="true">→</span>
          </Link>
        </div>
      </section>
    </main>
  );
}