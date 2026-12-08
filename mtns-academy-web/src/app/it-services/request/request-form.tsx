'use client';

import { useEffect, useState } from "react";
import { DASHBOARD_URL } from "@/lib/config";

type ServiceOption = {
  slug: string;
  title: string;
};

type Props = {
  services: ServiceOption[];
  selectedService: string;
};

export default function ITServiceRequestForm({ services, selectedService }: Props) {
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState('');
  const [success, setSuccess] = useState(false);

  const [authChecking, setAuthChecking] = useState(true);

  useEffect(() => {
    let active = true;

    const redirectToLogin = () => {
      const redirectPath = `${window.location.origin}${window.location.pathname}${window.location.search}`;
      const params = new URLSearchParams({ redirect: redirectPath });
      window.location.replace(`${DASHBOARD_URL}/login?${params.toString()}`);
    };

    const checkAuthentication = async () => {
      try {
        const response = await fetch("/api/auth/me/roles", {
          method: "GET",
          credentials: "include",
          cache: "no-store",
        });

        if (!response.ok) {
          redirectToLogin();
          return;
        }

        if (active) setAuthChecking(false);
      } catch {
        redirectToLogin();
      }
    };

    void checkAuthentication();

    return () => {
      active = false;
    };
  }, []);

  if (authChecking) {
    return (
      <div className="mx-auto max-w-2xl py-16 text-center" role="status">
        Checking your account...
      </div>
    );
  }
  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;

    setSubmitting(true);
    setMessage('');
    setSuccess(false);

    const form = event.currentTarget;
    const data = new FormData(form);

    const payload = {
      name: String(data.get('name') ?? '').trim(),
      email: String(data.get('email') ?? '').trim(),
      phone: String(data.get('phone') ?? '').trim(),
      service: String(data.get('service') ?? ''),
      project_title: String(data.get('project_title') ?? '').trim(),
      details: String(data.get('details') ?? '').trim(),
      budget: String(data.get('budget') ?? ''),
      timeline: String(data.get('timeline') ?? ''),
    };

    const files = data.getAll('attachments').filter(
      (item): item is File => item instanceof File && item.size > 0
    );

    if (files.length > 5) {
      setSubmitting(false);
      setMessage('You can upload a maximum of 5 files.');
      return;
    }

    if (files.some(file =>
      !/\.(pdf|doc|docx)$/i.test(file.name) ||
      file.size > 10 * 1024 * 1024
    )) {
      setSubmitting(false);
      setMessage('Only PDF, DOC and DOCX files up to 10 MB each are allowed.');
      return;
    }

    const multipart = new FormData();
    Object.entries(payload).forEach(([key, value]) => multipart.append(key, value));
    files.forEach(file => multipart.append('attachments', file));

    try {
      const response = await fetch('/api/it-services/requests', {
        method: 'POST',
        headers: { Accept: 'application/json' },
        body: multipart,
      });

      const result = await response.json().catch(() => null);

      if (!response.ok) {
        const detail = result?.detail;
        const errorMessage = Array.isArray(detail)
          ? detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join(' ')
          : typeof detail === 'string'
            ? detail
            : 'Your request could not be submitted. Please review the information and try again.';

        throw new Error(errorMessage);
      }

      const verificationEmailSent = Boolean(result?.data?.verification_email_sent);
      setSuccess(true);
      setMessage(
        verificationEmailSent
          ? 'Your project request was submitted and a receipt email was delivered to your registered email address.'
          : 'Your request was saved successfully, but the receipt email could not be delivered. Our team can resend it.',
      );
      form.reset();
    } catch (error) {
      setSuccess(false);
      setMessage(error instanceof Error ? error.message : 'Something went wrong. Please try again.');
    } finally {
      setSubmitting(false);
    }
  }

  const fieldClass = 'mt-2 w-full rounded-lg border border-input bg-background px-3 py-3 font-normal outline-none focus:ring-2 focus:ring-ring';

  return (
    <form onSubmit={handleSubmit} className="mt-7 space-y-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <label className="block text-sm font-medium">
          Your name
          <input name="name" required minLength={2} maxLength={160} autoComplete="name"
            placeholder="Enter your name" className={fieldClass} />
        </label>
        <label className="block text-sm font-medium">
          Email address
          <input name="email" type="email" required autoComplete="email"
            placeholder="you@example.com" className={fieldClass} />
        </label>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <label className="block text-sm font-medium">
          Phone number
          <input name="phone" type="tel" maxLength={32} autoComplete="tel"
            placeholder="Your contact number" className={fieldClass} />
        </label>
        <label className="block text-sm font-medium">
          Service required
          <select name="service" defaultValue={selectedService} required className={fieldClass}>
            <option value="" disabled>Select a service</option>
            {services.map(service => (
              <option key={service.slug} value={service.slug}>{service.title}</option>
            ))}
          </select>
        </label>
      </div>

      <label className="block text-sm font-medium">
        Project title
        <input name="project_title" maxLength={200}
          placeholder="What are you planning to build?" className={fieldClass} />
      </label>

      <label className="block text-sm font-medium">
        Project details
        <textarea name="details" required minLength={10} maxLength={10000} rows={5}
          placeholder="Describe your goals, required features and any relevant details..."
          className={`${fieldClass} resize-y`} />
      </label>

      <label className="block text-sm font-medium">
        Attach project files (optional)
        <input
          name="attachments"
          type="file"
          multiple
          accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          className={fieldClass}
        />
        <span className="mt-1 block text-xs text-muted-foreground">
          PDF, DOC or DOCX. Maximum 5 files, 10 MB each
        </span>
      </label>

      <div className="grid gap-5 sm:grid-cols-2">
        <label className="block text-sm font-medium">
          Estimated budget
          <select name="budget" defaultValue="" className={fieldClass}>
            <option value="">Select a range</option>
            <option value="Below ৳10,000">Below ৳10,000</option>
            <option value="৳10,000- ৳30,000">৳10,000 - ৳30,000</option>
            <option value="৳30,000 - ৳60,000"> ৳30,000 - ৳60,000</option>
            <option value="৳60,000-৳100,000">৳60,000 - ৳100,000</option>
            <option value="Above ৳100,000">Above ৳100,000</option>
            <option value="Not decided">Not decided yet</option>
          </select>
        </label>
        <label className="block text-sm font-medium">
          Expected timeline
          <select name="timeline" defaultValue="" className={fieldClass}>
            <option value="">Select a timeline</option>
            <option value="2 weeks">Within 2 weeks</option>
            <option value="1 month">Within 1 month</option>
            <option value="2-3 months">Within 2-3 months</option>
            <option value="Flexible">Flexible</option>
          </select>
        </label>
      </div>

      {message && (
        <p role="status" aria-live="polite"
          className={`rounded-lg border p-3 text-sm leading-6 ${
            success
              ? 'border-[var(--status-success-border)] bg-[var(--status-success-bg)] text-[var(--status-success)] dark:text-[var(--status-success)]'
              : 'border-destructive/30 bg-destructive/10 text-destructive'
          }`}>
          {message}
        </p>
      )}

      <button type="submit" disabled={submitting}
        className="w-full rounded-lg bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60">
        {submitting ? 'Submitting request...' : 'Submit project request'}
      </button>

      <p className="text-xs leading-5 text-muted-foreground">
        Your project information will be shared with the MTNS team for consultation and quotation purposes.
      </p>
    </form>
  );
}


