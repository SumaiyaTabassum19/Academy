"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

type Booking = Record<string, unknown>;

function readItems(value: unknown): Booking[] {
  if (!value || typeof value !== "object") return [];

  const outer = value as Record<string, unknown>;
  const data = outer.data ?? outer;
  if (Array.isArray(data)) return data as Booking[];

  if (data && typeof data === "object") {
    const record = data as Record<string, unknown>;
    if (Array.isArray(record.items)) return record.items as Booking[];
    if (Array.isArray(record.results)) return record.results as Booking[];
    if (Array.isArray(record.bookings)) return record.bookings as Booking[];
  }

  return [];
}

function field(
  item: Booking,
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

  return date.toLocaleString("en-BD", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function MyCounselingPage() {
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadBookings = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch("/api/counseling/bookings/me?limit=100&offset=0", {
        credentials: "include",
        cache: "no-store",
      });

      if (response.status === 401) {
        window.location.assign("/login?redirect=%2Fmy-counseling");
        return;
      }

      const body: unknown = await response.json().catch(() => null);

      if (!response.ok) {
        const message =
          body && typeof body === "object" &&
          typeof (body as Record<string, unknown>).message === "string"
            ? String((body as Record<string, unknown>).message)
            : "Unable to load your counseling bookings.";
        throw new Error(message);
      }

      setBookings(readItems(body));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load your counseling bookings.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBookings();
  }, [loadBookings]);

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-border bg-card p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-medium uppercase tracking-wider text-muted-foreground">
              Student Services
            </p>
            <h1 className="mt-2 text-2xl font-bold text-foreground">
              My Counseling Bookings
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              Track your counseling appointments and booking status.
            </p>
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => void loadBookings()}
              disabled={loading}
              className="rounded-xl border border-border px-4 py-2 text-sm font-semibold hover:bg-muted disabled:opacity-50"
            >
              Refresh
            </button>
            <Link
              href="/counseling/book"
              className="rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:opacity-90"
            >
              Book Counseling
            </Link>
          </div>
        </div>
      </section>

      {error && (
        <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300">
          {error}
        </div>
      )}

      <section className="space-y-3">
        {loading ? (
          <div className="rounded-2xl border border-border bg-card p-10 text-center text-sm text-muted-foreground">
            Loading your bookings...
          </div>
        ) : bookings.length === 0 && !error ? (
          <div className="rounded-2xl border border-dashed border-border bg-card p-10 text-center">
            <h2 className="font-semibold text-foreground">
              No counseling bookings yet
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              Your counseling bookings will appear here.
            </p>
            <Link
              href="/counseling/book"
              className="mt-5 inline-flex rounded-xl bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground hover:opacity-90"
            >
              Explore Booking Options
            </Link>
          </div>
        ) : (
          bookings.map((booking, index) => {
            const uuid = field(booking, ["uuid", "booking_uuid"], "");
            const status = field(booking, ["status", "booking_status"], "Unknown");
            const appointment = field(
              booking,
              ["scheduled_at", "slot_start", "start_at", "appointment_date", "created_at"],
            );
            const title = field(
              booking,
              ["package_name", "service_name", "title", "booking_type"],
              "Counseling Session",
            );

            return (
              <article
                key={uuid || index}
                className="rounded-2xl border border-border bg-card p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="font-semibold text-foreground">{title}</h2>
                    <p className="mt-2 text-sm text-muted-foreground">
                      Appointment: {appointment === "—" ? appointment : formatDate(appointment)}
                    </p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Booking reference: {uuid || "Unavailable"}
                    </p>
                  </div>
                  <span className="rounded-full bg-muted px-3 py-1 text-xs font-semibold capitalize text-foreground">
                    {status.replaceAll("_", " ")}
                  </span>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
                  <p className="text-sm font-semibold text-foreground">
                    {field(booking, ["amount", "price", "total_amount"], "Fee unavailable")}
                  </p>
                  {uuid && (
                    <Link
                      href={`/counseling/bookings/${encodeURIComponent(uuid)}`}
                      className="text-sm font-semibold text-primary hover:underline"
                    >
                      View Booking Details →
                    </Link>
                  )}
                </div>
              </article>
            );
          })
        )}
      </section>
    </div>
  );
}