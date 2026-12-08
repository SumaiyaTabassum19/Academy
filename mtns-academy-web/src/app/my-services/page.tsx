"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

type ServiceRequest = Record<string, unknown>;

type ServiceGroup = {
  label: string;
  endpoint: string;
  items: ServiceRequest[];
  error: string;
};

function readItems(value: unknown): ServiceRequest[] {
  if (!value || typeof value !== "object") return [];

  const outer = value as Record<string, unknown>;
  const data = outer.data ?? outer;

  if (Array.isArray(data)) return data as ServiceRequest[];

  if (data && typeof data === "object") {
    const record = data as Record<string, unknown>;

    for (const key of ["items", "results", "requests"]) {
      if (Array.isArray(record[key])) {
        return record[key] as ServiceRequest[];
      }
    }
  }

  return [];
}

function field(
  item: ServiceRequest,
  keys: string[],
  fallback = "—",
): string {
  for (const key of keys) {
    const value = item[key];

    if (typeof value === "string" && value.trim()) return value;
    if (typeof value === "number") return String(value);
  }

  return fallback;
}

function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return date.toLocaleDateString("en-BD", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export default function MyServicesPage() {
  const [groups, setGroups] = useState<ServiceGroup[]>([
    { label: "IT Services", endpoint: "/api/it-services/requests", items: [], error: "" },
    { label: "R&D Services", endpoint: "/api/rd-services/requests", items: [], error: "" },
  ]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeSection, setActiveSection] = useState<string | null>(null);

  const loadRequests = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const results = await Promise.all(
        groups.map(async (group) => {
          try {
            const response = await fetch(
              `${group.endpoint}?offset=0&limit=100`,
              {
                credentials: "include",
                cache: "no-store",
              },
            );

            if (response.status === 401) {
              window.location.assign("/login?redirect=%2Fmy-services");
              return { ...group, items: [], error: "" };
            }

            const body: unknown = await response.json().catch(() => null);

            if (!response.ok) {
              const message =
                body &&
                typeof body === "object" &&
                typeof (body as Record<string, unknown>).message === "string"
                  ? String((body as Record<string, unknown>).message)
                  : `Unable to load ${group.label.toLowerCase()}.`;

              return { ...group, items: [], error: message };
            }

            return { ...group, items: readItems(body), error: "" };
          } catch {
            return {
              ...group,
              items: [],
              error: `Unable to connect to ${group.label.toLowerCase()}.`,
            };
          }
        }),
      );

      setGroups(results);

      if (results.every((group) => group.error)) {
        setError("Unable to load your service requests. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }, [groups.map((group) => group.endpoint).join("|")]);

  useEffect(() => {
    void loadRequests();
  }, [loadRequests]);

  useEffect(() => {
    const syncHash = () => {
      const hash = window.location.hash.replace(/^#/, "");
      setActiveSection(
        hash === "it-services" || hash === "rd-services" ? hash : null,
      );
    };

    syncHash();
    window.addEventListener("hashchange", syncHash);

    return () => window.removeEventListener("hashchange", syncHash);
  }, []);

  useEffect(() => {
    if (!loading && activeSection) {
      document.getElementById(activeSection)?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }
  }, [activeSection, loading]);

  const total = groups.reduce((sum, group) => sum + group.items.length, 0);

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-border bg-card p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-medium uppercase tracking-wider text-muted-foreground">
              Student Services
            </p>
            <h1 className="mt-2 text-2xl font-bold text-foreground">
              My IT & R&D Services
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              View your submitted service requests and track their progress.
            </p>
          </div>

          <button
            type="button"
            onClick={() => void loadRequests()}
            disabled={loading}
            className="rounded-xl border border-border px-4 py-2 text-sm font-semibold hover:bg-muted disabled:opacity-50"
          >
            Refresh
          </button>
        </div>

        <div className="mt-6 grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl bg-muted/60 p-4">
            <p className="text-sm text-muted-foreground">Total Requests</p>
            <p className="mt-1 text-2xl font-bold text-foreground">
              {total}
            </p>
          </div>
          {groups.map((group) => (
            <div key={group.label} className="rounded-xl bg-muted/60 p-4">
              <p className="text-sm text-muted-foreground">{group.label}</p>
              <p className="mt-1 text-2xl font-bold text-foreground">
                {group.items.length}
              </p>
            </div>
          ))}
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300"
        >
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-2xl border border-border bg-card p-10 text-center text-sm text-muted-foreground">
          Loading your service requests...
        </div>
      ) : (
        groups
          .filter((group) => {
            if (!activeSection) return true;
            return activeSection === "it-services"
              ? group.label === "IT Services"
              : group.label === "R&D Services";
          })
          .map((group) => (
          <section id={group.label === "IT Services" ? "it-services" : "rd-services"} key={group.label} className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-foreground">
                {group.label}
              </h2>
              <span className="text-sm text-muted-foreground">
                {group.items.length} request(s)
              </span>
            </div>

            {group.error ? (
              <div
                role="alert"
                className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300"
              >
                {group.error}
              </div>
            ) : group.items.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-border bg-card p-7 text-center">
                <p className="font-semibold text-foreground">
                  No {group.label} requests yet
                </p>
                <p className="mt-2 text-sm text-muted-foreground">
                  Your submitted requests will appear here.
                </p>
              </div>
            ) : (
              group.items.map((item, index) => {
                const uuid = field(item, ["uuid", "request_uuid"], "");
                const title = field(
                  item,
                  ["project_title", "service_name", "service", "name"],
                  group.label === "IT Services" ? "IT Service Request" : "R&D Service Request",
                );
                const status = field(item, ["status"], "Unknown");
                const submitted = field(item, ["created_at", "submitted_at"]);
                const budget = field(item, ["budget", "budget_amount"]);
                const note = field(item, ["admin_note"], "");

                return (
                  <article
                    key={uuid || index}
                    className="rounded-2xl border border-border bg-card p-5"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <h3 className="font-semibold text-foreground">
                          {title}
                        </h3>
                        <p className="mt-1 text-xs text-muted-foreground">
                          Reference: {uuid || "Unavailable"}
                        </p>
                      </div>

                      <span className="rounded-full bg-muted px-3 py-1 text-xs font-semibold capitalize text-foreground">
                        {status.replaceAll("_", " ")}
                      </span>
                    </div>

                    <div className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                      <div>
                        <p className="text-muted-foreground">Submitted</p>
                        <p className="mt-1 font-medium text-foreground">
                          {submitted === "—" ? submitted : formatDate(submitted)}
                        </p>
                      </div>
                      <div>
                        <p className="text-muted-foreground">Budget</p>
                        <p className="mt-1 font-medium text-foreground">
                          {budget}
                        </p>
                      </div>
                    </div>

                    {note && (
                      <div className="mt-4 rounded-xl bg-muted/60 p-3">
                        <p className="text-xs font-semibold text-muted-foreground">
                          Admin Note
                        </p>
                        <p className="mt-1 text-sm text-foreground">{note}</p>
                      </div>
                    )}
                  </article>
                );
              })
            )}
          </section>
        ))
      )}

      <div className="flex flex-wrap gap-3">
        <Link
          href="/it-services"
          className="rounded-xl bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground hover:opacity-90"
        >
          Explore IT Services
        </Link>
        <Link
          href="/rd-services"
          className="rounded-xl border border-border px-5 py-2.5 text-sm font-semibold text-foreground hover:bg-muted"
        >
          Explore R&D Services
        </Link>
      </div>
    </div>
  );
}