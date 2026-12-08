'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

type Application = {
  uuid: string;
  scholarship_uuid: string;
  scholarship_title: string;
  full_name: string;
  status: string;
  education_level: string;
  institution: string;
  field_of_study: string;
  graduation_year: number;
  motivation_statement: string;
  created_at: string;
  admin_notes?: string | null;
};

function prettyStatus(status: string) {
  return status.replaceAll('_', ' ').replace(/\b\w/g, letter => letter.toUpperCase());
}

function formatDate(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat('en', { day: 'numeric', month: 'long', year: 'numeric' }).format(date);
}

export default function MyScholarshipApplicationsPage() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [signedOut, setSignedOut] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        const response = await fetch('/api/scholarship-applications/me', { cache: 'no-store' });
        const body = await response.json();

        if (!active) return;

        if (response.status === 401) {
          setSignedOut(true);
          return;
        }

        if (!response.ok) {
          throw new Error(body.detail ?? body.message ?? 'Unable to load your applications.');
        }

        setApplications(Array.isArray(body) ? body : []);
      } catch (cause) {
        if (active) setError(cause instanceof Error ? cause.message : 'Unable to load applications.');
      } finally {
        if (active) setLoading(false);
      }
    }

    void load();
    return () => { active = false; };
  }, []);

  return (
    <main className="mx-auto w-full max-w-5xl px-4 py-12 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-primary">MTNS Academy</p>
          <h1 className="mt-1 break-words text-2xl font-semibold tracking-tight sm:text-3xl">My Scholarship Applications</h1>
          <p className="mt-2 text-sm text-muted-foreground">Review your submitted applications and their latest status.</p>
        </div>
        <Link href="/scholarships" className="text-sm font-medium text-primary hover:underline">
          Browse scholarships
        </Link>
      </div>

      {loading && <p className="mt-8 text-sm text-muted-foreground">Loading applications…</p>}
      {error && <p role="alert" className="mt-8 rounded-md border border-destructive/30 bg-destructive/10 p-4 text-sm">{error}</p>}
      {signedOut && (
        <div className="mt-8 rounded-lg border border-border p-5">
          <p className="text-sm">Please sign in from a scholarship detail page to view your applications.</p>
          <Link href="/scholarships" className="mt-3 inline-block text-sm font-medium text-primary hover:underline">Go to scholarships</Link>
        </div>
      )}

      {!loading && !error && !signedOut && applications.length === 0 && (
        <div className="mt-8 min-w-0 rounded-lg border border-border p-4 sm:p-6">
          <p className="font-medium">You have not submitted any scholarship applications yet.</p>
          <Link href="/scholarships" className="mt-3 inline-block text-sm font-medium text-primary hover:underline">Explore available scholarships</Link>
        </div>
      )}

      <div className="mt-8 space-y-4">
        {applications.map(application => (
          <article key={application.uuid} className="rounded-lg border border-border bg-card p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold">{application.scholarship_title}</h2>
                <p className="mt-1 text-xs text-muted-foreground">Submitted {formatDate(application.created_at)}</p>
              </div>
              <span className="rounded-full border border-primary/30 px-3 py-1 text-xs font-semibold text-primary">
                {prettyStatus(application.status)}
              </span>
            </div>
            <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
              <div><dt className="text-muted-foreground">Education</dt><dd className="mt-1 font-medium">{application.education_level}</dd></div>
              <div><dt className="text-muted-foreground">Institution</dt><dd className="mt-1 font-medium">{application.institution}</dd></div>
              <div><dt className="text-muted-foreground">Field of study</dt><dd className="mt-1 font-medium">{application.field_of_study}</dd></div>
              <div><dt className="text-muted-foreground">Graduation year</dt><dd className="mt-1 font-medium">{application.graduation_year}</dd></div>
            </dl>
            {application.admin_notes && (
              <div className="mt-4 rounded-md bg-muted p-3">
                <p className="text-xs font-semibold">Review note</p>
                <p className="mt-1 whitespace-pre-line text-sm">{application.admin_notes}</p>
              </div>
            )}
          </article>
        ))}
      </div>
    </main>
  );
}


