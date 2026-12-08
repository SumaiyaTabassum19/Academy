'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

type Profile = {
  email: string;
  phone_number: string;
  first_name?: string | null;
  last_name?: string | null;
};

type ApiResult = {
  data?: Record<string, unknown>;
  detail?: string;
  message?: string;
};

type Props = {
  scholarshipUuid: string;
};

const inputClass =
  'mt-1 w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground outline-none focus:border-primary';
const labelClass = 'block text-sm font-medium';

async function readJson(response: Response): Promise<ApiResult> {
  try {
    return await response.json() as ApiResult;
  } catch {
    return {};
  }
}

function errorMessage(body: ApiResult, fallback: string) {
  const detail = body.detail ?? body.message;
  if (typeof detail === 'string') {
    if (detail === 'APPLICATION_ALREADY_SUBMITTED') {
      return 'You have already submitted an application for this scholarship.';
    }
    if (detail === 'APPLICATION_DEADLINE_PASSED') {
      return 'The application deadline has passed.';
    }
    if (detail === 'STUDENT_ROLE_REQUIRED') {
      return 'Only a Student account can submit scholarship applications.';
    }
    return detail;
  }
  return fallback;
}

export function ScholarshipApplication({ scholarshipUuid }: Props) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [checking, setChecking] = useState(true);
  const [isStudent, setIsStudent] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [otp, setOtp] = useState('');
  const [needsOtp, setNeedsOtp] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone_number: '',
    education_level: '',
    institution: '',
    field_of_study: '',
    graduation_year: new Date().getFullYear(),
    motivation_statement: '',
  });

  async function loadSession() {
    setChecking(true);
    try {
      const [profileResponse, rolesResponse] = await Promise.all([
        fetch('/api/auth/profile', { cache: 'no-store' }),
        fetch('/api/auth/me/roles', { cache: 'no-store' }),
      ]);

      if (!profileResponse.ok || !rolesResponse.ok) {
        setProfile(null);
        setIsStudent(false);
        return;
      }

      const profileBody = await readJson(profileResponse);
      const rolesBody = await readJson(rolesResponse);
      const currentProfile = profileBody.data as Profile | undefined;
      const roles = rolesBody.data?.roles;

      if (!currentProfile || !Array.isArray(roles)) {
        setProfile(null);
        setIsStudent(false);
        return;
      }

      setProfile(currentProfile);
      setIsStudent(roles.includes('student'));
      setEmail(currentProfile.email);

      const fullName = [currentProfile.first_name, currentProfile.last_name]
        .filter(Boolean)
        .join(' ');

      setForm(previous => ({
        ...previous,
        full_name: fullName || previous.full_name,
        email: currentProfile.email || previous.email,
        phone_number: currentProfile.phone_number || previous.phone_number,
      }));
    } catch {
      setProfile(null);
      setIsStudent(false);
    } finally {
      setChecking(false);
    }
  }

  useEffect(() => {
    void loadSession();
  }, []);

  async function handleLogin(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      const body = await readJson(response);

      if (!response.ok) {
        throw new Error(errorMessage(body, 'Unable to sign in. Please check your credentials.'));
      }

      if (body.data?.two_factor_required === true) {
        setNeedsOtp(true);
        setMessage('A verification code has been sent to your email.');
      } else {
        await loadSession();
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to sign in.');
    } finally {
      setBusy(false);
    }
  }

  async function handleOtp(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch('/api/auth/2fa/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, code: otp }),
      });
      const body = await readJson(response);

      if (!response.ok) {
        throw new Error(errorMessage(body, 'The verification code could not be confirmed.'));
      }

      setNeedsOtp(false);
      setPassword('');
      setOtp('');
      await loadSession();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Verification failed.');
    } finally {
      setBusy(false);
    }
  }

  function updateField(
    field: keyof typeof form,
    value: string | number,
  ) {
    setForm(previous => ({ ...previous, [field]: value }));
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch('/api/scholarship-applications', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scholarship_uuid: scholarshipUuid,
          ...form,
        }),
      });
      const body = await readJson(response);

      if (!response.ok) {
        throw new Error(errorMessage(body, 'Your application could not be submitted.'));
      }

      setMessage('Your scholarship application has been submitted successfully.');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Application submission failed.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section id="apply-with-mtns" className="mt-10 rounded-xl border border-border bg-card p-5 sm:p-7">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">Apply through MTNS Academy</h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            Submit your scholarship application and track its review status from your MTNS account.
          </p>
        </div>
        <Link
          href="/my-scholarship-applications"
          className="text-sm font-medium text-primary hover:underline"
        >
          My applications
        </Link>
      </div>

      {message && (
        <p role="status" className="mt-4 rounded-md border border-accent/40 bg-accent/10 p-3 text-sm">
          {message}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-4 rounded-md border border-destructive/30 bg-destructive/10 p-3 text-sm">
          {error}
        </p>
      )}

      {checking ? (
        <p className="mt-5 text-sm text-muted-foreground">Checking your account…</p>
      ) : !profile ? (
        <div className="mt-5">
          {needsOtp ? (
            <form onSubmit={handleOtp} className="max-w-md space-y-4">
              <p className="text-sm text-muted-foreground">
                Enter the verification code sent to {email}.
              </p>
              <label className={labelClass}>
                Email verification code
                <input
                  className={inputClass}
                  value={otp}
                  onChange={event => setOtp(event.target.value)}
                  inputMode="numeric"
                  pattern="[0-9]{4,8}"
                  minLength={4}
                  maxLength={8}
                  required
                />
              </label>
              <button disabled={busy} className="rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground disabled:opacity-60">
                {busy ? 'Verifying…' : 'Verify and continue'}
              </button>
            </form>
          ) : (
            <form onSubmit={handleLogin} className="max-w-md space-y-4">
              <p className="text-sm font-medium">Sign in with your MTNS Student account to apply.</p>
              <label className={labelClass}>
                Email
                <input
                  className={inputClass}
                  type="email"
                  value={email}
                  onChange={event => setEmail(event.target.value)}
                  autoComplete="email"
                  required
                />
              </label>
              <label className={labelClass}>
                Password
                <input
                  className={inputClass}
                  type="password"
                  value={password}
                  onChange={event => setPassword(event.target.value)}
                  autoComplete="current-password"
                  required
                />
              </label>
              <button disabled={busy} className="rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground disabled:opacity-60">
                {busy ? 'Signing in…' : 'Sign in to apply'}
              </button>
            </form>
          )}
        </div>
      ) : !isStudent ? (
        <p className="mt-5 text-sm text-muted-foreground">
          You are signed in, but this feature is available only to accounts with the Student role.
        </p>
      ) : (
        <form onSubmit={handleSubmit} className="mt-6 grid gap-4 sm:grid-cols-2">
          <label className={labelClass}>
            Full name
            <input className={inputClass} value={form.full_name} onChange={event => updateField('full_name', event.target.value)} minLength={2} maxLength={200} required />
          </label>
          <label className={labelClass}>
            Email
            <input className={inputClass} type="email" value={form.email} onChange={event => updateField('email', event.target.value)} maxLength={320} required />
          </label>
          <label className={labelClass}>
            Phone number
            <input className={inputClass} type="tel" value={form.phone_number} onChange={event => updateField('phone_number', event.target.value)} minLength={5} maxLength={40} required />
          </label>
          <label className={labelClass}>
            Education level
            <input className={inputClass} value={form.education_level} onChange={event => updateField('education_level', event.target.value)} placeholder="e.g. Bachelor's / Master's" minLength={2} maxLength={150} required />
          </label>
          <label className={labelClass}>
            Institution
            <input className={inputClass} value={form.institution} onChange={event => updateField('institution', event.target.value)} minLength={2} maxLength={250} required />
          </label>
          <label className={labelClass}>
            Field of study
            <input className={inputClass} value={form.field_of_study} onChange={event => updateField('field_of_study', event.target.value)} minLength={2} maxLength={200} required />
          </label>
          <label className={labelClass}>
            Graduation year
            <input className={inputClass} type="number" value={form.graduation_year} onChange={event => updateField('graduation_year', Number(event.target.value))} min={1950} max={2100} required />
          </label>
          <label className={`${labelClass} sm:col-span-2`}>
            Motivation statement
            <textarea
              className={inputClass}
              value={form.motivation_statement}
              onChange={event => updateField('motivation_statement', event.target.value)}
              minLength={30}
              maxLength={10000}
              rows={6}
              placeholder="Explain why you are applying and how this scholarship supports your academic goals."
              required
            />
            <span className="mt-1 block text-xs font-normal text-muted-foreground">
              Minimum 30 characters. {form.motivation_statement.length}/10000
            </span>
          </label>
          <div className="sm:col-span-2">
            <button disabled={busy} className="rounded-md bg-primary px-5 py-3 text-sm font-medium text-primary-foreground disabled:opacity-60">
              {busy ? 'Submitting…' : 'Submit scholarship application'}
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
