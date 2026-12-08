'use client';

import { useEffect, useMemo, useState } from 'react';
import type { FormEvent } from 'react';
import type {
  PublicConsultancyService,
  PublicInstructorProfile,
  ConsultancyApplicationQuestion,
} from '@/lib/api';

type Props = {
  profiles: PublicInstructorProfile[];
  initialConsultantSlug: string;
  initialServiceSlug: string;
};

type Answers = Record<string, string | string[]>;

const inputClass =
  'mt-1 w-full rounded-lg border border-input bg-card px-3 py-2.5 text-sm text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20';

const labelClass = 'block text-sm font-medium text-foreground';

function QuestionField({
  question,
  value,
  onChange,
}: {
  question: ConsultancyApplicationQuestion;
  value: string | string[] | undefined;
  onChange: (value: string | string[]) => void;
}) {
  const required = Boolean(question.required);
  const options = question.options ?? [];

  if (question.type === 'file') {
    return (
      <div className="rounded-lg border border-dashed border-input bg-muted p-4">
        <p className={labelClass}>
          {question.label}
          {required && <span className="ml-1 text-destructive">*</span>}
        </p>
        <p className="mt-1 text-xs text-muted-foreground">
          Upload supporting documents in the Attachments section below.
        </p>
      </div>
    );
  }

  if (question.type === 'dropdown' || question.type === 'select') {
    return (
      <label className={labelClass}>
        {question.label}
        {required && <span className="ml-1 text-destructive">*</span>}
        <select
          className={inputClass}
          required={required}
          value={typeof value === 'string' ? value : ''}
          onChange={(event) => onChange(event.target.value)}
        >
          <option value="">Select an option</option>
          {options.map((option) => (
            <option key={option} value={option}>{option}</option>
          ))}
        </select>
      </label>
    );
  }

  if (question.type === 'radio') {
    return (
      <fieldset>
        <legend className={labelClass}>
          {question.label}
          {required && <span className="ml-1 text-destructive">*</span>}
        </legend>
        <div className="mt-2 space-y-2">
          {options.map((option) => (
            <label key={option} className="flex items-center gap-2 text-sm text-foreground">
              <input
                type="radio"
                name={`question-${question.key}`}
                value={option}
                required={required}
                checked={value === option}
                onChange={() => onChange(option)}
              />
              {option}
            </label>
          ))}
        </div>
      </fieldset>
    );
  }

  if (question.type === 'checkbox') {
    const selected = Array.isArray(value) ? value : [];
    return (
      <fieldset>
        <legend className={labelClass}>
          {question.label}
          {required && <span className="ml-1 text-destructive">*</span>}
        </legend>
        <div className="mt-2 space-y-2">
          {options.map((option) => (
            <label key={option} className="flex items-center gap-2 text-sm text-foreground">
              <input
                type="checkbox"
                checked={selected.includes(option)}
                onChange={(event) => {
                  onChange(
                    event.target.checked
                      ? [...selected, option]
                      : selected.filter((item) => item !== option),
                  );
                }}
              />
              {option}
            </label>
          ))}
        </div>
        {required && selected.length === 0 && (
          <input
            tabIndex={-1}
            aria-hidden="true"
            required
            value=""
            onChange={() => {}}
            className="pointer-events-none h-0 w-0 opacity-0"
          />
        )}
      </fieldset>
    );
  }

  if (question.type === 'textarea' || question.type === 'long_text') {
    return (
      <label className={labelClass}>
        {question.label}
        {required && <span className="ml-1 text-destructive">*</span>}
        <textarea
          className={inputClass}
          rows={4}
          required={required}
          placeholder={question.placeholder ?? ''}
          value={typeof value === 'string' ? value : ''}
          onChange={(event) => onChange(event.target.value)}
        />
      </label>
    );
  }

  return (
    <label className={labelClass}>
      {question.label}
      {required && <span className="ml-1 text-destructive">*</span>}
      <input
        className={inputClass}
        type={question.type === 'date' ? 'date' : 'text'}
        required={required}
        placeholder={question.placeholder ?? ''}
        value={typeof value === 'string' ? value : ''}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

export default function ConsultancyApplicationForm({
  profiles,
  initialConsultantSlug,
  initialServiceSlug,
}: Props) {
  const normalizeLookup = (value: string) =>
    value.toLowerCase().normalize('NFKD').replace(/[\\u0300-\\u036f]/g, '').replace(/[^a-z0-9]/g, '');

  const initialProfile = profiles.find((profile) =>
    normalizeLookup(profile.slug) === normalizeLookup(initialConsultantSlug) ||
    normalizeLookup(profile.display_name) === normalizeLookup(initialConsultantSlug)
  );

  const initialService = initialProfile?.services?.find((service) =>
    normalizeLookup(service.slug) === normalizeLookup(initialServiceSlug) ||
    normalizeLookup(service.name) === normalizeLookup(initialServiceSlug)
  );
  const [consultantSlug, setConsultantSlug] = useState(initialConsultantSlug);
  const [serviceUuid, setServiceUuid] = useState(initialService?.uuid ?? '');
  const [subject, setSubject] = useState('');
  const [details, setDetails] = useState('');
  const [targetCountry, setTargetCountry] = useState('');
  const [targetUniversity, setTargetUniversity] = useState('');
  const [preferredTimeline, setPreferredTimeline] = useState('');
  const [answers, setAnswers] = useState<Answers>({});
  const [files, setFiles] = useState<File[]>([]);

  const [checkingSession, setCheckingSession] = useState(true);
  const [signedIn, setSignedIn] = useState(false);
  const [isStudent, setIsStudent] = useState(false);
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login');

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [password2, setPassword2] = useState('');
  const [username, setUsername] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');

  const [busy, setBusy] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [completed, setCompleted] = useState(false);
  const [applicationUuid, setApplicationUuid] = useState('');

  const selectedProfile = useMemo(
    () => profiles.find((profile) =>
      normalizeLookup(profile.slug) === normalizeLookup(consultantSlug) ||
      normalizeLookup(profile.display_name) === normalizeLookup(consultantSlug)
    ) ?? null,
    [profiles, consultantSlug],
  );

  const services = useMemo(
    () => selectedProfile?.services ?? [],
    [selectedProfile],
  );

  const selectedService = useMemo(
    () => services.find((service) => service.uuid === serviceUuid) ?? null,
    [services, serviceUuid],
  );

  useEffect(() => {
    let alive = true;

    fetch('/api/auth/profile', { cache: 'no-store' })
      .then(async (response) => {
        if (!alive || !response.ok) return;

        setSignedIn(true);

        const rolesResponse = await fetch('/api/auth/me/roles', {
          cache: 'no-store',
          headers: { Accept: 'application/json' },
        });

        if (!rolesResponse.ok) {
          throw new Error('Unable to verify your account role. Please sign in again.');
        }

        const result = await rolesResponse.json();
        const roles = result?.data?.roles ?? result?.roles ?? [];
        const normalized = Array.isArray(roles)
          ? roles.filter((role): role is string => typeof role === 'string')
          : [];

        if (alive) setIsStudent(normalized.includes('student'));
      })
      .catch((err) => {
        if (alive && err instanceof Error) setError(err.message);
      })
      .finally(() => {
        if (alive) setCheckingSession(false);
      });

    return () => {
      alive = false;
    };
  }, []);

  function updateAnswer(key: string, value: string | string[]) {
    setAnswers((current) => ({ ...current, [key]: value }));
  }

  function validateFiles(selected: File[]) {
    if (selected.length > 5) {
      return 'You can upload a maximum of 5 attachments.';
    }

    const allowedExtensions = ['.pdf', '.doc', '.docx'];

    for (const file of selected) {
      const extension = file.name.toLowerCase().slice(file.name.lastIndexOf('.'));

      if (!allowedExtensions.includes(extension)) {
        return 'Only PDF, DOC and DOCX files are allowed.';
      }

      if (file.size > 10 * 1024 * 1024) {
        return `File "${file.name}" exceeds the 10 MB limit.`;
      }
    }

    return '';
  }

  async function authenticate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setNotice('');
    setBusy(true);

    try {
      if (authMode === 'register') {
        const derivedUsername =
          username.trim() || email.split('@')[0].replace(/[^a-zA-Z0-9_.-]/g, '');

        const response = await fetch('/api/auth/register', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email,
            password,
            password2,
            username: derivedUsername,
            phone_number: phoneNumber,
            first_name: firstName || undefined,
            last_name: lastName || undefined,
          }),
        });

        const result = await response.json().catch(() => ({}));

        if (!response.ok) {
          throw new Error(
            result?.detail || result?.message || 'Registration failed. Please check your information.',
          );
        }

        setAuthMode('login');
        setPassword('');
        setPassword2('');
        setNotice(
          'Registration submitted successfully. Please sign in with your new account. If account activation is required, complete it first.',
        );
        return;
      }

      const response = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });

      const result = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          result?.detail || result?.message || 'Login failed. Check your credentials.',
        );
      }

      if (result?.data?.two_factor_required) {
        setNotice(
          'Two-factor verification is required. Complete the verification process before submitting your application.',
        );
        return;
      }

      const rolesResponse = await fetch('/api/auth/me/roles', {
        cache: 'no-store',
        headers: { Accept: 'application/json' },
      });

      if (!rolesResponse.ok) {
        throw new Error('Unable to verify your account role. Please try signing in again.');
      }

      const rolesResult = await rolesResponse.json();
      const roles = rolesResult?.data?.roles ?? rolesResult?.roles ?? [];
      const normalized = Array.isArray(roles)
        ? roles.filter((role): role is string => typeof role === 'string')
        : [];

      setSignedIn(true);
      setIsStudent(normalized.includes('student'));
      setPassword('');
      setNotice(
        normalized.includes('student')
          ? 'Successfully signed in.'
          : 'You are signed in, but consultancy applications are available only to student accounts.',
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to authenticate.');
    } finally {
      setBusy(false);
    }
  }

  async function submitApplication(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setNotice('');

    if (!signedIn || !isStudent) {
      setError('Please sign in with a student account before applying.');
      return;
    }

    if (!selectedProfile || !selectedService) {
      setError('Please select a consultant and one of their consultancy services.');
      return;
    }

    const fileError = validateFiles(files);
    if (fileError) {
      setError(fileError);
      return;
    }

    for (const question of selectedService.application_questions ?? []) {
      if (!question.required) continue;
      if (question.type === 'file') {
        if (files.length === 0) {
          setError(`Please upload a document for: ${question.label}`);
          return;
        }
        continue;
      }
      const answer = answers[question.key];
      const missing = Array.isArray(answer)
        ? answer.length === 0
        : !String(answer ?? '').trim();
      if (missing) {
        setError(`Please answer: ${question.label}`);
        return;
      }
    }

    setSubmitting(true);

    try {
      const formData = new FormData();
      formData.append('service_uuid', selectedService.uuid);
      formData.append('consultant_profile_uuid', selectedProfile.uuid);
      formData.append('subject', subject);
      formData.append('details', details);
      formData.append('target_country', targetCountry);
      formData.append('target_university', targetUniversity);
      formData.append('preferred_timeline', preferredTimeline);
      formData.append('answers', JSON.stringify(answers));

      files.forEach((file) => formData.append('files', file));

      const response = await fetch('/api/consultancy/requests/apply', {
        method: 'POST',
        body: formData,
      });

      const result = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          result?.detail || result?.message || 'Unable to submit your application.',
        );
      }

      setApplicationUuid(typeof result?.data?.uuid === 'string' ? result.data.uuid : '');
      setCompleted(true);
      setNotice('Your consultancy application has been submitted successfully.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to submit your application.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:py-14">
      <div className="mb-8">
        <p className="text-sm font-semibold uppercase tracking-wider text-primary">
          GuidanceHub · Consultancy
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-foreground">
          Consultancy Application
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-muted-foreground">
          Select a consultant and service, provide your requirements, and submit
          your application with any supporting documents.
        </p>
      </div>

      {error && (
        <div role="alert" className="mb-5 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">
          {error}
        </div>
      )}

      {notice && (
        <div role="status" className="mb-5 rounded-lg border border-primary/30 bg-accent p-4 text-sm text-accent-foreground">
          {notice}
        </div>
      )}

      {completed ? (
        <section className="rounded-xl border border-[var(--status-success-border)] bg-[var(--status-success-bg)] p-6">
          <h2 className="text-lg font-semibold text-[var(--status-success)]">Application submitted</h2>
          <p className="mt-2 text-sm text-[var(--status-success)]">
            Your application has been received. You can track its review status and
            payment decision from your applications page.
          </p>
          {applicationUuid && (
            <p className="mt-3 break-all text-xs text-[var(--status-success)]">
              Application reference: {applicationUuid}
            </p>
          )}
          <div className="mt-4 flex flex-wrap gap-3">
            <a href="/consultancy/my-applications" className="inline-flex rounded-lg bg-primary px-4 py-2.5 text-sm font-semibold text-primary-foreground hover:bg-primary/90">
              My Applications
            </a>
            <a href="/consultancy" className="inline-flex rounded-lg border border-[var(--status-success-border)] px-4 py-2.5 text-sm font-semibold text-[var(--status-success)] hover:bg-[var(--status-success-bg)]">
              Back to Consultancy
            </a>
          </div>
        </section>
      ) : (
        <>
          {checkingSession ? (
            <div className="rounded-xl border border-border p-6 text-sm text-muted-foreground">
              Checking your account session...
            </div>
          ) : !signedIn ? (
            <section className="rounded-xl border border-border bg-card p-5 shadow-sm sm:p-7">
              <h2 className="text-xl font-semibold text-foreground">
                Sign in or create a student account
              </h2>
              <p className="mt-2 text-sm text-muted-foreground">
                You must be signed in with a student account before submitting a consultancy application.
              </p>

              <div className="mt-5 flex gap-2 border-b border-border">
                <button
                  type="button"
                  onClick={() => { setAuthMode('login'); setError(''); setNotice(''); }}
                  className={`border-b-2 px-4 py-2 text-sm font-semibold ${authMode === 'login' ? 'border-primary text-primary' : 'border-transparent text-muted-foreground'}`}
                >
                  Sign in
                </button>
                <button
                  type="button"
                  onClick={() => { setAuthMode('register'); setError(''); setNotice(''); }}
                  className={`border-b-2 px-4 py-2 text-sm font-semibold ${authMode === 'register' ? 'border-primary text-primary' : 'border-transparent text-muted-foreground'}`}
                >
                  Register
                </button>
              </div>

              <form onSubmit={authenticate} className="mt-5 space-y-4">
                {authMode === 'register' && (
                  <>
                    <div className="grid gap-4 sm:grid-cols-2">
                      <label className={labelClass}>
                        First name
                        <input className={inputClass} value={firstName} onChange={(e) => setFirstName(e.target.value)} />
                      </label>
                      <label className={labelClass}>
                        Last name
                        <input className={inputClass} value={lastName} onChange={(e) => setLastName(e.target.value)} />
                      </label>
                    </div>
                    <label className={labelClass}>
                      Username
                      <input className={inputClass} value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Leave blank to use your email prefix" />
                    </label>
                    <label className={labelClass}>
                      Phone number
                      <input className={inputClass} type="tel" required value={phoneNumber} onChange={(e) => setPhoneNumber(e.target.value)} placeholder="+8801XXXXXXXXX" />
                      <span className="mt-1 block text-xs font-normal text-muted-foreground">Use international format, including country code.</span>
                    </label>
                  </>
                )}

                <label className={labelClass}>
                  Email address
                  <input className={inputClass} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
                </label>

                <label className={labelClass}>
                  Password
                  <input className={inputClass} type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete={authMode === 'login' ? 'current-password' : 'new-password'} />
                </label>

                {authMode === 'register' && (
                  <label className={labelClass}>
                    Confirm password
                    <input className={inputClass} type="password" required minLength={8} value={password2} onChange={(e) => setPassword2(e.target.value)} autoComplete="new-password" />
                  </label>
                )}

                <button
                  type="submit"
                  disabled={busy}
                  className="w-full rounded-lg bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {busy ? 'Please wait...' : authMode === 'login' ? 'Sign in' : 'Create account'}
                </button>
              </form>
            </section>
          ) : !isStudent ? (
            <section className="rounded-xl border border-[var(--status-warning-border)] bg-[var(--status-warning-bg)] p-5 text-sm text-[var(--status-warning)]">
              You are signed in, but this account does not have the student role.
              Please sign in with a student account to submit a consultancy application.
            </section>
          ) : (
            <form onSubmit={submitApplication} className="space-y-7">
              <section className="rounded-xl border border-border bg-card p-5 shadow-sm sm:p-7">
                <h2 className="text-lg font-semibold text-foreground">Consultant and service</h2>

                <div className="mt-5 space-y-4">
                  <label className={labelClass}>
                    Selected Consultant
                    {initialConsultantSlug ? (
                      <input className={inputClass} value={selectedProfile?.display_name ?? initialConsultantSlug} readOnly />
                    ) : (
                      <select
                        className={inputClass}
                        required
                        value={consultantSlug}
                        onChange={(event) => {
                          setConsultantSlug(event.target.value);
                          setServiceUuid('');
                          setAnswers({});
                        }}
                      >
                        <option value="">Choose a consultant</option>
                        {profiles.map((profile) => (
                          <option key={profile.uuid} value={profile.slug}>
                            {profile.display_name}
                          </option>
                        ))}
                      </select>
                    )}
                  </label>

                  {selectedProfile && (
                    <div className="rounded-lg bg-muted p-3 text-sm text-muted-foreground">
                      <p className="font-medium text-foreground">{selectedProfile.display_name}</p>
                      {selectedProfile.professional_title && <p>{selectedProfile.professional_title}</p>}
                    </div>
                  )}

                  <label className={labelClass}>
                    Selected Consultancy Service
                    <select
                      className={inputClass}
                      required
                      value={serviceUuid}
                      onChange={(event) => {
                        setServiceUuid(event.target.value);
                        setAnswers({});
                      }}
                      disabled={!selectedProfile}
                    >
                      <option value="">Choose a service</option>
                      {services.map((service) => (
                        <option key={service.uuid} value={service.uuid}>
                          {service.name}{` - ${Number(service.default_fee ?? 0) > 0 ? `${service.currency ?? 'BDT'} ${Number(service.default_fee).toFixed(2)}` : 'Free'}`}
                        </option>
                      ))}
                    </select>
                  </label>
        {selectedService && (
          <div className="rounded-lg border border-primary/30 bg-accent p-4 text-sm">
            <p className="font-semibold text-foreground">
              {Number(selectedService.default_fee ?? 0) > 0
                ? `Service Fee: ${selectedService.currency ?? 'BDT'} ${Number(selectedService.default_fee).toFixed(2)}`
                : 'Service Fee: Free'}
            </p>
            <p className="mt-1 text-muted-foreground">
              This is the default service fee. The Consultancy team will review your application and confirm the final payable amount. Payment will only be requested after approval.
            </p>
          </div>
        )}

                  {selectedProfile && services.length === 0 && (
                    <p className="text-sm text-[var(--status-warning)]">
                      No consultancy services are currently listed for this consultant.
                    </p>
                  )}
                </div>
              </section>

              <section className="rounded-xl border border-border bg-card p-5 shadow-sm sm:p-7">
                <h2 className="text-lg font-semibold text-foreground">Application details</h2>

                <div className="mt-5 space-y-4">
                  <label className={labelClass}>
                    Subject
                    <input className={inputClass} required minLength={3} maxLength={240} value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Briefly describe your application" />
                  </label>

                  <label className={labelClass}>
                    Details
                    <textarea className={inputClass} required minLength={10} rows={5} value={details} onChange={(e) => setDetails(e.target.value)} placeholder="Explain your requirements and what assistance you need..." />
                  </label>

                  <div className="grid gap-4 sm:grid-cols-2">
                    <label className={labelClass}>
                      Target Country
                      <input className={inputClass} value={targetCountry} onChange={(e) => setTargetCountry(e.target.value)} placeholder="e.g. United Kingdom" />
                    </label>
                    <label className={labelClass}>
                      Target University
                      <input className={inputClass} value={targetUniversity} onChange={(e) => setTargetUniversity(e.target.value)} placeholder="University name (if known)" />
                    </label>
                  </div>

                  <label className={labelClass}>
                    Preferred Timeline
                    <input className={inputClass} value={preferredTimeline} onChange={(e) => setPreferredTimeline(e.target.value)} placeholder="e.g. Fall 2027 / Within 3 months" />
                  </label>
                </div>
              </section>

              {selectedService && (selectedService.application_questions ?? []).length > 0 && (
                <section className="rounded-xl border border-border bg-card p-5 shadow-sm sm:p-7">
                  <h2 className="text-lg font-semibold text-foreground">Additional questions</h2>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Please answer the questions configured for this consultancy service.
                  </p>
                  <div className="mt-5 space-y-5">
                    {(selectedService.application_questions ?? []).map((question) => (
                      <QuestionField
                        key={question.key}
                        question={question}
                        value={answers[question.key]}
                        onChange={(value) => updateAnswer(question.key, value)}
                      />
                    ))}
                  </div>
                </section>
              )}

              <section className="rounded-xl border border-border bg-card p-5 shadow-sm sm:p-7">
                <h2 className="text-lg font-semibold text-foreground">Attachments</h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  Optional supporting documents. Maximum 5 files, PDF/DOC/DOCX, up to 10 MB per file.
                </p>
                <input
                  className="mt-4 block w-full text-sm text-foreground file:mr-4 file:rounded-lg file:border-0 file:bg-accent file:px-4 file:py-2 file:font-semibold file:text-primary hover:file:bg-accent"
                  type="file"
                  multiple
                  accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                  onChange={(event) => {
                    const selected = Array.from(event.target.files ?? []);
                    const validationError = validateFiles(selected);
                    if (validationError) {
                      setError(validationError);
                      event.target.value = '';
                      setFiles([]);
                    } else {
                      setError('');
                      setFiles(selected);
                    }
                  }}
                />
                {files.length > 0 && (
                  <ul className="mt-3 space-y-1 text-xs text-muted-foreground">
                    {files.map((file) => (
                      <li key={`${file.name}-${file.size}`}>{file.name} · {(file.size / 1024 / 1024).toFixed(2)} MB</li>
                    ))}
                  </ul>
                )}
              </section>

              <button
                type="submit"
                disabled={submitting || !selectedService || !selectedProfile}
                className="w-full rounded-lg bg-primary px-5 py-3.5 text-sm font-semibold text-primary-foreground hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? 'Submitting application...' : 'Submit Consultancy Application'}
              </button>
            </form>
          )}
        </>
      )}
    </main>
  );
}
