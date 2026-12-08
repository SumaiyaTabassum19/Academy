"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

type Job = {
  uuid: string; slug: string; title: string; department: string;
  employment_type: string; location: string; workplace_type: string;
  salary_range?: string | null; summary: string; description: string;
  responsibilities: string; requirements: string; benefits?: string | null;
  application_deadline?: string | null;
};

export default function CareerDetailPage() {
  const params = useParams<{ slug: string }>();
  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!params.slug) return;
    fetch(`/api/career/jobs/${encodeURIComponent(params.slug)}`, { cache: "no-store" })
      .then(async (r) => {
        const body = await r.json();
        if (!r.ok) throw new Error(body.message || "Position not found.");
        return body.data?.data ?? body.data ?? body;
      })
      .then(setJob)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [params.slug]);

  if (loading) return <main className="min-h-screen px-6 py-24 text-center text-muted-foreground">Loading position...</main>;
  if (error || !job) return (
    <main className="min-h-screen px-6 py-24 text-center">
      <h1 className="text-2xl font-bold">Position unavailable</h1>
      <p className="mt-3 text-muted-foreground">{error || "This position may have been closed."}</p>
      <Link href="/career" className="mt-6 inline-block font-bold text-primary">← Back to careers</Link>
    </main>
  );

  const sections = [
    ["About this role", job.description],
    ["Responsibilities", job.responsibilities],
    ["Requirements", job.requirements],
    ...(job.benefits ? [["Benefits", job.benefits]] : []),
  ];

  return (
    <main className="min-h-screen bg-muted">
      <header className="bg-primary px-6 py-16 text-primary-foreground">
        <div className="mx-auto max-w-5xl">
          <Link href="/career" className="text-sm font-semibold text-primary-foreground hover:text-primary-foreground">← All careers</Link>
          <div className="mt-8 flex flex-wrap gap-2 text-xs font-bold">
            <span className="rounded-full bg-primary-foreground/15 px-3 py-1 text-primary-foreground">{job.department}</span>
            <span className="rounded-full bg-background/10 px-3 py-1">{job.employment_type}</span>
          </div>
          <h1 className="mt-5 text-4xl font-extrabold sm:text-5xl">{job.title}</h1>
          <p className="mt-5 max-w-3xl text-lg leading-8 text-primary-foreground/80">{job.summary}</p>
          <div className="mt-7 flex flex-wrap gap-x-6 gap-y-3 text-sm text-primary-foreground/80">
            <span>📍 {job.location}</span>
            <span>🏢 {job.workplace_type}</span>
            {job.salary_range && <span>Salary: {job.salary_range}</span>}
            {job.application_deadline && <span>Deadline: {job.application_deadline}</span>}
          </div>
          <Link href={`/career/apply/${encodeURIComponent(job.slug)}`} className="mt-9 inline-flex rounded-lg bg-primary-foreground px-7 py-3.5 font-bold text-foreground hover:bg-primary-foreground/90">
            Apply for this position →
          </Link>
        </div>
      </header>

      <div className="mx-auto grid max-w-5xl gap-10 px-6 py-14 lg:grid-cols-[1fr_280px]">
        <div className="space-y-10">
          {sections.map(([heading, content]) => (
            <section key={heading}>
              <h2 className="text-2xl font-bold">{heading}</h2>
              <div className="mt-4 whitespace-pre-line leading-8 text-muted-foreground">{content}</div>
            </section>
          ))}
        </div>
        <aside className="h-fit rounded-2xl border border-border bg-background p-6 shadow-sm">
          <h3 className="text-lg font-bold">Interested in this role?</h3>
          <p className="mt-3 text-sm leading-6 text-muted-foreground">Submit your application with your resume and a short introduction.</p>
          <Link href={`/career/apply/${encodeURIComponent(job.slug)}`} className="mt-6 block rounded-lg bg-primary px-5 py-3 text-center font-bold text-primary-foreground hover:bg-primary/90">
            Apply Now
          </Link>
          <p className="mt-4 text-xs text-muted-foreground">You can apply without creating an account.</p>
        </aside>
      </div>
    </main>
  );
}