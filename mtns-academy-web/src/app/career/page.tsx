"use client";

import Image from 'next/image';

import Link from "next/link";
import { useEffect, useState } from "react";

type Job = {
  uuid: string; slug: string; title: string; department: string;
  employment_type: string; location: string; workplace_type: string;
  salary_range?: string | null; summary: string;
  application_deadline?: string | null;
};

export default function CareerPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("/api/career/jobs", { cache: "no-store" })
      .then(async (r) => {
        const body = await r.json();
        if (!r.ok) throw new Error(body.message || "Could not load careers.");
        return body.data?.data ?? body.data ?? body;
      })
      .then((data) => setJobs(data.items ?? []))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <main className="min-h-screen bg-background text-foreground">
      <section className="relative overflow-hidden bg-primary px-6 py-14 text-primary-foreground sm:py-18">
        <div className="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-primary-foreground/10 blur-3xl" />
        <div className="relative mx-auto grid max-w-6xl items-center gap-6 lg:grid-cols-2 lg:gap-10">
          <div className="relative z-10">
            <p className="mb-5 text-sm font-bold uppercase tracking-[0.3em] text-primary-foreground">Careers at MTNS Academy</p>
            <h1 className="max-w-4xl text-4xl font-extrabold leading-tight sm:text-6xl">
              Build your future.<br /><span className="text-primary-foreground">Make an impact.</span>
            </h1>
            <p className="mt-7 max-w-2xl text-lg leading-8 text-primary-foreground/80">
              Join a team passionate about education, technology and innovation.
              Help us create opportunities and meaningful learning experiences.
            </p>
            <a href="#open-positions" className="mt-9 inline-flex rounded-lg bg-primary-foreground px-7 py-3.5 font-bold text-foreground transition hover:bg-primary-foreground/90">
              Explore Open Positions
            </a>
          </div>
          <div className="relative mx-auto w-full max-w-xl">
            <Image src="/images/Career Section.png" alt="MTNS Academy careers and education illustration" width={1200} height={800} priority className="h-auto w-full object-contain" />
          </div>
        </div>
      </section>

      <section className="px-6 py-20">
        <div className="mx-auto grid max-w-6xl gap-12 md:grid-cols-2">
          <div>
            <p className="text-sm font-bold uppercase tracking-widest text-primary">Why MTNS Academy</p>
            <h2 className="mt-3 text-3xl font-bold">Work that makes a difference.</h2>
            <p className="mt-5 leading-8 text-muted-foreground">
              We bring together educators, developers and creative thinkers to
              make quality education and technology accessible. Every role
              contributes to a larger mission.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            {[
              ["01", "Learn & grow", "Build skills through meaningful challenges."],
              ["02", "Collaborate", "Work with a team that shares knowledge."],
              ["03", "Create impact", "Contribute to real products and services."],
              ["04", "Take ownership", "Bring ideas forward and make them happen."],
            ].map(([n, title, desc]) => (
              <div key={n} className="rounded-2xl border border-border p-5">
                <span className="text-sm font-bold text-primary">{n}</span>
                <h3 className="mt-3 font-bold">{title}</h3>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="open-positions" className="bg-muted px-6 py-20">
        <div className="mx-auto max-w-6xl">
          <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-sm font-bold uppercase tracking-widest text-primary">Join our team</p>
              <h2 className="mt-2 text-3xl font-bold">Open Positions</h2>
              <p className="mt-3 text-muted-foreground">Explore current opportunities at MTNS Academy.</p>
            </div>
            <span className="rounded-full bg-background px-4 py-2 text-sm font-semibold text-muted-foreground shadow-sm">
              {jobs.length} {jobs.length === 1 ? "position" : "positions"}
            </span>
          </div>

          {loading && <p className="py-12 text-center text-muted-foreground">Loading opportunities...</p>}
          {error && <p className="rounded-xl bg-destructive/10 p-5 text-destructive">{error}</p>}
          {!loading && !error && jobs.length === 0 && (
            <div className="rounded-2xl border border-dashed border-border bg-background px-6 py-16 text-center">
              <h3 className="text-xl font-bold">No open positions right now</h3>
              <p className="mt-2 text-muted-foreground">Please check back later for new opportunities.</p>
            </div>
          )}
          <div className="grid gap-5 md:grid-cols-2">
            {jobs.map((job) => (
              <article key={job.uuid} className="rounded-2xl border border-border bg-background p-7 transition hover:-translate-y-1 hover:shadow-lg">
                <div className="flex flex-wrap gap-2 text-xs font-semibold">
                  <span className="rounded-full bg-muted px-3 py-1 text-primary">{job.department}</span>
                  <span className="rounded-full bg-muted px-3 py-1 text-muted-foreground">{job.employment_type}</span>
                </div>
                <h3 className="mt-5 text-xl font-bold">{job.title}</h3>
                <p className="mt-3 line-clamp-3 leading-7 text-muted-foreground">{job.summary}</p>
                <div className="mt-5 flex flex-wrap gap-x-5 gap-y-2 text-sm text-muted-foreground">
                  <span>📍 {job.location}</span>
                  <span>🏢 {job.workplace_type}</span>
                </div>
                {job.application_deadline && (
                  <p className="mt-3 text-sm text-muted-foreground">Deadline: {job.application_deadline}</p>
                )}
                <Link href={`/career/${encodeURIComponent(job.slug)}`} className="mt-7 inline-flex font-bold text-primary hover:text-primary">
                  View position and apply →
                </Link>
              </article>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}