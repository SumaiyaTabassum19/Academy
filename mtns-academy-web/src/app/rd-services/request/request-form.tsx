"use client";

import { useEffect, useState } from "react";
import { DASHBOARD_URL } from "@/lib/config";

type Props = {
  services: { slug: string; title: string }[];
  selectedService: string;
};

const fieldClass = "mt-2 w-full rounded-lg border border-input bg-card px-4 py-3 text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20";

export default function RDServiceRequestForm({ services, selectedService }: Props) {
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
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
    setLoading(true);
    setMessage("");
    setSuccess(false);

    const form = event.currentTarget;
    const formData = new FormData(form);

    const payload = {
      name: String(formData.get("name") || "").trim(),
      email: String(formData.get("email") || "").trim(),
      phone: String(formData.get("phone") || "").trim(),
      audience_type: String(formData.get("audience_type") || "individual"),
      organization: String(formData.get("organization") || "").trim(),
      service: String(formData.get("service") || ""),
      project_title: String(formData.get("project_title") || "").trim(),
      details: String(formData.get("details") || "").trim(),
      budget: String(formData.get("budget") || "").trim(),
      timeline: String(formData.get("timeline") || "").trim()
    };

    const files = formData.getAll("attachments").filter(
      (item): item is File => item instanceof File && item.size > 0
    );

    if (files.length > 5) {
      setLoading(false);
      setMessage("You can upload a maximum of 5 files.");
      return;
    }

    if (files.some(file =>
      !/\.(pdf|doc|docx)$/i.test(file.name) ||
      file.size > 10 * 1024 * 1024
    )) {
      setLoading(false);
      setMessage("Only PDF, DOC and DOCX files up to 10 MB each are allowed.");
      return;
    }

    const multipart = new FormData();
    Object.entries(payload).forEach(([key, value]) => multipart.append(key, value));
    files.forEach(file => multipart.append("attachments", file));

    try {
      const response = await fetch("/api/rd-services/requests", {
        method: "POST",
        headers: { Accept: "application/json" },
        body: multipart
      });

      const result = await response.json().catch(() => null);

      if (!response.ok) {
        const detail = result?.detail;
        const errorText = Array.isArray(detail)
          ? detail.map((item: { msg?: string }) => item.msg).join(", ")
          : typeof detail === "string" ? detail : "Unable to submit your request. Please try again.";
        throw new Error(errorText);
      }

      const verificationEmailSent = Boolean(result?.data?.verification_email_sent);
      setSuccess(true);
      setMessage(
        verificationEmailSent
          ? "Your R&D request was submitted and a receipt email was delivered to your registered email address."
          : "Your request was saved successfully, but the receipt email could not be delivered. Our team can resend it."
      );
      form.reset();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid gap-5 md:grid-cols-2">
        <label className="block text-sm font-semibold text-foreground">
          Full name *
          <input name="name" required minLength={2} maxLength={160} className={fieldClass} placeholder="Your full name" />
        </label>
        <label className="block text-sm font-semibold text-foreground">
          Email address *
          <input name="email" type="email" required className={fieldClass} placeholder="you@example.com" />
        </label>
        <label className="block text-sm font-semibold text-foreground">
          Phone number
          <input name="phone" type="tel" maxLength={32} className={fieldClass} placeholder="+880..." />
        </label>
        <label className="block text-sm font-semibold text-foreground">
          I am submitting as *
          <select name="audience_type" required defaultValue="individual" className={fieldClass}>
            <option value="individual">Individual</option>
            <option value="student_researcher">Student / Researcher</option>
            <option value="university">University</option>
            <option value="business">Business</option>
            <option value="institution">Other Institution</option>
          </select>
        </label>
        <label className="block text-sm font-semibold text-foreground">
          Organization / University
          <input name="organization" maxLength={200} className={fieldClass} placeholder="Organization name (if applicable)" />
        </label>
        <label className="block text-sm font-semibold text-foreground">
          Research service *
          <select name="service" required defaultValue={selectedService} className={fieldClass}>
            <option value="" disabled>Select a service</option>
            {services.map(service => <option key={service.slug} value={service.slug}>{service.title}</option>)}
          </select>
        </label>
        <label className="block text-sm font-semibold text-foreground md:col-span-2">
          Project / Research title
          <input name="project_title" maxLength={200} className={fieldClass} placeholder="Brief title of your research or project" />
        </label>
        <label className="block text-sm font-semibold text-foreground">
          Estimated budget
          <select name="budget" className={fieldClass} defaultValue="">
            <option value="">Not decided yet</option>
            <option value="Under BDT 10,000">Under BDT 10,000</option>
            <option value="BDT 10,000-30,000">BDT 10,000-30,000</option>
            <option value="BDT 30,000-75,000">BDT 30,000-75,000</option>
            <option value="BDT 75,000-150,000">BDT 75,000-150,000</option>
            <option value="Above BDT 150,000">Above BDT 150,000</option>
            <option value="Open to discussion">Open to discussion</option>
          </select>
        </label>
        <label className="block text-sm font-semibold text-foreground">
          Expected timeline
          <select name="timeline" className={fieldClass} defaultValue="">
            <option value="">Not decided yet</option>
            <option value="Within 2 weeks">Within 2 weeks</option>
            <option value="2-4 weeks">2-4 weeks</option>
            <option value="1-3 months">1-3 months</option>
            <option value="3-6 months">3-6 months</option>
            <option value="More than 6 months">More than 6 months</option>
            <option value="Flexible">Flexible</option>
          </select>
        </label>
        <label className="block text-sm font-semibold text-foreground md:col-span-2">
          Attach research files (optional)
          <input
            name="attachments"
            type="file"
            multiple
            accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            className={fieldClass}
          />
          <span className="mt-2 block text-xs font-normal text-muted-foreground">
            PDF, DOC or DOCX. Maximum 5 files, 10 MB each
          </span>
        </label>
        <label className="block text-sm font-semibold text-foreground md:col-span-2">
          Research requirements and project details *
          <textarea name="details" required minLength={10} maxLength={10000} rows={7} className={fieldClass} placeholder="Describe your research problem, objectives, expected outcomes, available data and any specific requirements..." />
          <span className="mt-2 block text-xs font-normal text-muted-foreground">Please do not include passwords, sensitive personal information or confidential raw research data in this initial form.</span>
        </label>
      </div>

      {message && (
        <p role="status" className={`rounded-lg p-4 text-sm ${success ? "bg-[var(--status-success-bg)] text-[var(--status-success)]" : "bg-destructive/10 text-destructive"}`}>
          {message}
        </p>
      )}

      <button type="submit" disabled={loading} className="rounded-lg bg-primary px-7 py-3 font-semibold text-primary-foreground hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60">
        {loading ? "Submitting..." : "Submit Research Request"}
      </button>
    </form>
  );
}


