"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

type PaymentRecord = Record<string, unknown>;

function getItems(value: unknown): PaymentRecord[] {
  if (!value || typeof value !== "object") return [];

  const outer = value as Record<string, unknown>;
  const data =
    outer.data && typeof outer.data === "object"
      ? (outer.data as Record<string, unknown>)
      : outer;

  if (Array.isArray(data)) return data as PaymentRecord[];
  if (Array.isArray(data.items)) return data.items as PaymentRecord[];
  if (Array.isArray(data.results)) return data.results as PaymentRecord[];

  return [];
}

function getText(
  item: PaymentRecord,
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

function getAmount(item: PaymentRecord): string {
  const value = item.amount ?? item.total_amount ?? item.paid_amount;

  if (typeof value !== "number" && typeof value !== "string") {
    return "Amount unavailable";
  }

  const amount = Number(value);
  if (!Number.isFinite(amount)) return "Amount unavailable";

  const currency =
    typeof item.currency === "string" ? item.currency.toUpperCase() : "BDT";

  return `${currency} ${amount.toLocaleString("en-BD", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function getDate(item: PaymentRecord): string {
  const value =
    item.created_at ?? item.paid_at ?? item.updated_at ?? item.payment_date;

  if (typeof value !== "string") return "Date unavailable";

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;

  return date.toLocaleString("en-BD", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function statusClass(status: string): string {
  const normalized = status.toLowerCase();

  if (["paid", "completed", "success", "succeeded"].includes(normalized)) {
    return "bg-green-100 text-green-800 dark:bg-green-950/40 dark:text-green-300";
  }

  if (["failed", "cancelled", "refunded"].includes(normalized)) {
    return "bg-red-100 text-red-800 dark:bg-red-950/40 dark:text-red-300";
  }

  return "bg-amber-100 text-amber-800 dark:bg-amber-950/40 dark:text-amber-300";
}

export default function PaymentsPage() {
  const [payments, setPayments] = useState<PaymentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadPayments = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch("/api/payments/me", {
        credentials: "include",
        cache: "no-store",
      });

      if (response.status === 401) {
        window.location.assign("/login?redirect=%2Fpayments");
        return;
      }

      const body: unknown = await response.json().catch(() => null);

      if (!response.ok) {
        const message =
          body && typeof body === "object" &&
          typeof (body as Record<string, unknown>).message === "string"
            ? String((body as Record<string, unknown>).message)
            : "Unable to load your payment history.";

        throw new Error(message);
      }

      setPayments(getItems(body));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load your payment history.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPayments();
  }, [loadPayments]);

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-border bg-card p-6 sm:p-8">
        <p className="text-sm font-medium uppercase tracking-wider text-muted-foreground">
          Student Account
        </p>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-foreground">
              My Payments
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              View your course and service payment history.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void loadPayments()}
            disabled={loading}
            className="rounded-xl border border-border px-4 py-2 text-sm font-semibold text-foreground transition hover:bg-muted disabled:opacity-50"
          >
            {loading ? "Loading..." : "Refresh"}
          </button>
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

      <section className="rounded-2xl border border-border bg-card p-5 sm:p-6">
        <div className="mb-5 flex items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              Payment History
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Your account transactions
            </p>
          </div>
          {!loading && (
            <span className="rounded-full bg-muted px-3 py-1 text-xs font-semibold text-muted-foreground">
              {payments.length} records
            </span>
          )}
        </div>

        {loading ? (
          <p className="py-12 text-center text-sm text-muted-foreground">
            Loading payment history...
          </p>
        ) : payments.length === 0 && !error ? (
          <div className="rounded-xl border border-dashed border-border px-5 py-12 text-center">
            <h3 className="font-semibold text-foreground">
              No payment records found
            </h3>
            <p className="mt-2 text-sm text-muted-foreground">
              Your payments will appear here after a transaction is recorded.
            </p>
            <Link
              href="/my-courses"
              className="mt-5 inline-flex rounded-xl bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground hover:opacity-90"
            >
              View My Courses
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {payments.map((payment, index) => {
              const status = getText(
                payment,
                ["status", "payment_status"],
                "Unknown",
              );

              const title = getText(
                payment,
                [
                  "course_title",
                  "service_name",
                  "payment_type",
                  "target_type",
                  "purpose",
                  "description",
                ],
                "Payment",
              );

              const reference = getText(
                payment,
                ["merchant_ref", "transaction_id", "uuid", "reference"],
              );

              return (
                <article
                  key={reference !== "—" ? reference : index}
                  className="rounded-xl border border-border p-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h3 className="font-semibold text-foreground">
                        {title.replaceAll("_", " ")}
                      </h3>
                      <p className="mt-1 break-all text-xs text-muted-foreground">
                        Reference: {reference}
                      </p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        {getDate(payment)}
                      </p>
                    </div>
                    <div className="text-left sm:text-right">
                      <p className="font-bold tabular-nums text-foreground">
                        {getAmount(payment)}
                      </p>
                      <span
                        className={`mt-2 inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${statusClass(status)}`}
                      >
                        {status.replaceAll("_", " ")}
                      </span>
                    </div>
                  </div>
                  <div className="mt-3 border-t border-border pt-3 text-xs text-muted-foreground">
                    Provider: {getText(payment, ["provider", "payment_provider"])}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}