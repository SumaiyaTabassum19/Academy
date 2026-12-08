"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";

type Job = { title: string; slug: string; department: string; location: string };

export default function CareerApplyPage() {
  const params = useParams<{ slug: string }>();
  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    fetch(`/api/career/jobs/${encodeURIComponent(params.slug)}`, { cache: "no-store" })
      .then(async (r) => {
        const body = await r.json();
        if (!r.ok) throw new Error(body.message || "This position is unavailable.");
        return body.data?.data ?? body.data ?? body;
      })
      .then(setJob)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [params.slug]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");
    const form = event.currentTarget;
    const data = new FormData(form);
    data.set("job_slug", params.slug);
    const resume = data.get("resume") as File;
    if (!resume || resume.size === 0) {
      setError("Please attach your resume.");
      return;
    }
    if (resume.size > 5 * 1024 * 1024) {
      setError("Resume must be 5 MB or smaller.");
      return;
    }
    const extension = resume.name.split(".").pop()?.toLowerCase();
    if (!["pdf", "doc", "docx"].includes(extension || "")) {
      setError("Only PDF, DOC and DOCX files are accepted.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await fetch("/api/career/applications", {
        method: "POST",
        body: data,
      });
      const body = await response.json();
      if (!response.ok) {
        const detail = body.detail;
        throw new Error(typeof detail === "string" ? detail : body.message || "Application could not be submitted.");
      }
      setSuccess(body.data?.message || body.message || "Your application has been submitted successfully.");
      form.reset();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <main className="min-h-screen px-6 py-24 text-center">Loading application form...</main>;
  if (!job) return (
    <main className="min-h-screen px-6 py-24 text-center">
      <h1 className="text-2xl font-bold">Application unavailable</h1>
      <p className="mt-3 text-muted-foreground">{error}</p>
      <Link href="/career" className="mt-6 inline-block font-bold text-primary">Back to careers</Link>
    </main>
  );

  const field = "mt-2 w-full rounded-lg border border-border bg-background px-4 py-3 text-foreground outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20";

  return (
    <main className="min-h-screen bg-muted px-5 py-12">
      <div className="mx-auto max-w-3xl">
        <Link href={`/career/${encodeURIComponent(job.slug)}`} className="text-sm font-semibold text-primary">← Back to position</Link>
        <div className="mt-7 rounded-2xl bg-primary p-8 text-primary-foreground">
          <p className="text-sm font-bold uppercase tracking-widest text-primary-foreground">Career application</p>
          <h1 className="mt-3 text-3xl font-extrabold">{job.title}</h1>
          <p className="mt-3 text-primary-foreground/80">{job.department} · {job.location}</p>
        </div>

        <form onSubmit={submit} className="mt-7 space-y-6 rounded-2xl border border-border bg-background p-6 shadow-sm sm:p-9">
          <div>
            <h2 className="text-xl font-bold">Your information</h2>
            <p className="mt-1 text-sm text-muted-foreground">Complete the form below. No account is required.</p>
          </div>

          {error && <div role="alert" className="rounded-lg bg-destructive/10 p-4 text-sm text-destructive">{error}</div>}
          {success && <div role="status" className="rounded-lg bg-primary/10 p-4 text-sm text-primary">{success}</div>}

          <div className="grid gap-5 sm:grid-cols-2">
            <label className="block text-sm font-semibold">Full Name *
              <input name="full_name" required minLength={2} maxLength={200} autoComplete="name" className={field} placeholder="Your full name" />
            </label>
            <label className="block text-sm font-semibold">Email Address *
              <input name="email" type="email" required maxLength={320} autoComplete="email" className={field} placeholder="you@example.com" />
            </label>
            <label className="block text-sm font-semibold">Phone Number *
              <input name="phone" type="tel" required minLength={5} maxLength={40} autoComplete="tel" className={field} placeholder="+880..." />
            </label>
            <label className="block text-sm font-semibold">Portfolio / LinkedIn URL
              <input name="portfolio_url" type="url" maxLength={1000} className={field} placeholder="https://" />
            </label>
          </div>

          <label className="block text-sm font-semibold">Cover Letter *
            <textarea name="cover_letter" required minLength={10} maxLength={5000} rows={7} className={field} placeholder="Tell us about yourself and why you are interested in this role..." />
            <span className="mt-1 block text-xs font-normal text-muted-foreground">Maximum 5,000 characters.</span>
          </label>

          <label className="block text-sm font-semibold">Resume / CV *
            <input name="resume" type="file" required accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document" className={`${field} file:mr-4 file:rounded-md file:border-0 file:bg-muted file:px-4 file:py-2 file:font-semibold file:text-foreground`} />
            <span className="mt-2 block text-xs font-normal text-muted-foreground">PDF, DOC or DOCX · Maximum file size 5 MB.</span>
          </label>

          <button type="submit" disabled={submitting} className="w-full rounded-lg bg-primary px-6 py-4 font-bold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60">
            {submitting ? "Submitting application..." : "Submit Application"}
          </button>
          <p className="text-center text-xs text-muted-foreground">Your information will be used only for recruitment purposes.</p>
        </form>
      </div>
    </main>
  );
}