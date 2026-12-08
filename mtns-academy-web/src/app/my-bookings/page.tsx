"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

type Item = Record<string, unknown>;

type BookingGroup = {
  title: string;
  items: Item[];
  error: string;
};

function extractItems(payload: unknown, keys: string[]): Item[] {
  if (!payload || typeof payload !== "object") return [];

  const root = payload as Record<string, unknown>;
  const data = root.data ?? payload;

  if (Array.isArray(data)) return data as Item[];

  if (data && typeof data === "object") {
    const record = data as Record<string, unknown>;

    for (const key of keys) {
      if (Array.isArray(record[key])) return record[key] as Item[];
    }

    if (Array.isArray(record.items)) return record.items as Item[];
    if (Array.isArray(record.results)) return record.results as Item[];
  }

  if (Array.isArray(root.items)) return root.items as Item[];
  return [];
}

function value(item: Item, keys: string[], fallback = "Not available"): string {
  for (const key of keys) {
    const found = item[key];
    if (typeof found === "string" && found.trim()) return found;
    if (typeof found === "number") return String(found);
  }
  return fallback;
}

function humanize(input: string): string {
  return input.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function displayDate(input: string): string {
  if (input === "Not available") return input;
  const date = new Date(input);
  if (Number.isNaN(date.getTime())) return input;
  return date.toLocaleString("en-BD", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function MyBookingsPage() {
  const [groups, setGroups] = useState<BookingGroup[]>([
    { title: "Counseling Bookings", items: [], error: "" },
    { title: "Consultancy Bookings", items: [], error: "" },
  ]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadBookings = useCallback(async () => {
    setLoading(true);
    setError("");

    const endpoints = [
      {
        title: "Counseling Bookings",
        url: "/api/counseling/bookings/me?limit=100&offset=0",
        keys: ["bookings"],
      },
      {
        title: "Consultancy Bookings",
        url: "/api/consultancy/requests/me",
        keys: ["requests"],
      },
    ];

    const results = await Promise.all(
      endpoints.map(async (endpoint): Promise<BookingGroup> => {
        try {
          const response = await fetch(endpoint.url, {
            credentials: "include",
            cache: "no-store",
          });

          if (response.status === 401) {
            window.location.assign("/login?redirect=%2Fmy-bookings");
            return { title: endpoint.title, items: [], error: "" };
          }

          const payload: unknown = await response.json().catch(() => null);

          if (!response.ok) {
            const record =
              payload && typeof payload === "object"
                ? payload as Record<string, unknown>
                : {};
            const message =
              typeof record.message === "string"
                ? record.message
                : typeof record.detail === "string"
                  ? record.detail
                  : `Unable to load ${endpoint.title.toLowerCase()}.`;

            return { title: endpoint.title, items: [], error: message };
          }

          return {
            title: endpoint.title,
            items: extractItems(payload, endpoint.keys),
            error: "",
          };
        } catch {
          return {
            title: endpoint.title,
            items: [],
            error: `Unable to connect to ${endpoint.title.toLowerCase()}.`,
          };
        }
      }),
    );

    setGroups(results);

    if (results.every((group) => group.error)) {
      setError("Unable to load your bookings. Please refresh and try again.");
    }

    setLoading(false);
  }, []);

  useEffect(() => {
    void loadBookings();
  }, [loadBookings]);

  const total = groups.reduce((sum, group) => sum + group.items.length, 0);

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-border bg-card p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wider text-primary">
              Student Portal
            </p>
            <h1 className="mt-2 text-2xl font-bold text-foreground sm:text-3xl">
              My Booking
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              View your Counseling bookings and Consultancy applications in one place.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void loadBookings()}
            disabled={loading}
            className="rounded-xl border border-border px-4 py-2 text-sm font-semibold hover:bg-muted disabled:opacity-50"
          >
            {loading ? "Refreshing..." : "Refresh"}
          </button>
        </div>

        <div className="mt-6 grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl bg-muted/60 p-4">
            <p className="text-sm text-muted-foreground">Total bookings</p>
            <p className="mt-1 text-2xl font-bold tabular-nums">{total}</p>
          </div>
          {groups.map((group) => (
            <div key={group.title} className="rounded-xl bg-muted/60 p-4">
              <p className="text-sm text-muted-foreground">{group.title}</p>
              <p className="mt-1 text-2xl font-bold tabular-nums">{group.items.length}</p>
            </div>
          ))}
        </div>
      </section>

      {error && (
        <div role="alert" className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-2xl border border-border bg-card p-10 text-center text-sm text-muted-foreground">
          Loading your bookings...
        </div>
      ) : (
        groups.map((group) => (
          <section key={group.title} className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-lg font-bold text-foreground">{group.title}</h2>
              <span className="text-sm text-muted-foreground">
                {group.items.length} record(s)
              </span>
            </div>

            {group.error ? (
              <div role="alert" className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">
                {group.error}
              </div>
            ) : group.items.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-border bg-card p-8 text-center">
                <p className="font-semibold text-foreground">
                  No {group.title.toLowerCase()} yet
                </p>
                <p className="mt-2 text-sm text-muted-foreground">
                  Your submitted bookings and applications will appear here.
                </p>
                <Link
                  href={group.title === "Counseling Bookings" ? "/counseling" : "/consultancy"}
                  className="mt-4 inline-flex rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-primary-foreground"
                >
                  Explore {group.title === "Counseling Bookings" ? "Counseling" : "Consultancy"}
                </Link>
              </div>
            ) : (
              <div className="space-y-3">
                {group.items.map((item, index) => {
                  const uuid = value(item, ["uuid", "booking_uuid", "request_uuid"], "");
                  const isCounseling = group.title === "Counseling Bookings";
                  const title = value(
                    item,
                    isCounseling
                      ? ["package_name", "service_name", "title", "booking_type"]
                      : ["subject", "service_title", "service_name"],
                    isCounseling ? "Counseling Session" : "Consultancy Application",
                  );
                  const status = value(item, ["status", "booking_status"], "Unknown");
                  const date = value(
                    item,
                    isCounseling
                      ? ["scheduled_at", "start_time", "slot_start", "appointment_date", "created_at"]
                      : ["created_at", "submitted_at"],
                  );
                  const paymentStatus = value(item, ["payment_status"], "Not available");
                  const amount = value(
                    item,
                    isCounseling
                      ? ["payment_amount", "amount", "price", "total_amount"]
                      : ["approved_amount"],
                    "Not available",
                  );
                  const currency = value(item, ["payment_currency", "currency"], "BDT");

                  return (
                    <article key={uuid || `${group.title}-${index}`} className="rounded-2xl border border-border bg-card p-5">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className="text-xs font-semibold uppercase tracking-wider text-primary">
                            {isCounseling ? "Counseling" : "Consultancy"}
                          </p>
                          <h3 className="mt-1 break-words font-semibold text-foreground">{title}</h3>
                          {uuid && (
                            <p className="mt-1 break-all text-xs text-muted-foreground">
                              Reference: {uuid}
                            </p>
                          )}
                        </div>
                        <span className="rounded-full bg-muted px-3 py-1 text-xs font-semibold capitalize text-foreground">
                          {humanize(status)}
                        </span>
                      </div>

                      <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
                        <div>
                          <dt className="text-muted-foreground">
                            {isCounseling ? "Appointment" : "Submitted"}
                          </dt>
                          <dd className="mt-1 font-medium text-foreground">{displayDate(date)}</dd>
                        </div>
                        <div>
                          <dt className="text-muted-foreground">Payment</dt>
                          <dd className="mt-1 font-medium text-foreground">{humanize(paymentStatus)}</dd>
                        </div>
                        <div>
                          <dt className="text-muted-foreground">
                            {isCounseling ? "Amount" : "Approved amount"}
                          </dt>
                          <dd className="mt-1 font-medium text-foreground">
                            {amount === "Not available" ? amount : `${currency} ${amount}`}
                          </dd>
                        </div>
                      </dl>

                      <div className="mt-4 flex flex-wrap gap-3 border-t border-border pt-4">
                        {isCounseling && uuid ? (
                          <Link
                            href={`/counseling/bookings/${encodeURIComponent(uuid)}`}
                            className="text-sm font-semibold text-primary hover:underline"
                          >
                            View Booking Details →
                          </Link>
                        ) : (
                          <Link
                            href="/consultancy/my-applications"
                            className="text-sm font-semibold text-primary hover:underline"
                          >
                            View Application & Payment Details →
                          </Link>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        ))
      )}
    </div>
  );
}