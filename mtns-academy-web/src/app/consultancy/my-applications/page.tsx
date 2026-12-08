'use client';

import { useCallback, useEffect, useState } from 'react';

type ConsultancyRequest = {
  uuid: string;
  subject?: string;
  service_name?: string;
  service_title?: string;
  status: string;
  payment_type?: 'free' | 'paid';
  approved_amount?: number | string;
  currency?: string;
  payment_status?: string;
  created_at?: string;
};

function extractRequests(payload: unknown): ConsultancyRequest[] {
  if (!payload || typeof payload !== 'object') return [];

  const root = payload as {
    data?: unknown;
    items?: unknown;
  };

  const data = root.data;

  if (Array.isArray(data)) return data as ConsultancyRequest[];

  if (data && typeof data === 'object') {
    const nested = data as { items?: unknown; requests?: unknown };
    if (Array.isArray(nested.items)) {
      return nested.items as ConsultancyRequest[];
    }
    if (Array.isArray(nested.requests)) {
      return nested.requests as ConsultancyRequest[];
    }
  }

  if (Array.isArray(root.items)) {
    return root.items as ConsultancyRequest[];
  }

  return [];
}

export default function MyConsultancyApplicationsPage() {
  const [requests, setRequests] = useState<ConsultancyRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [payingId, setPayingId] = useState<string | null>(null);
  const [error, setError] = useState('');

  const loadRequests = useCallback(async () => {
    setLoading(true);
    setError('');

    try {
      const response = await fetch('/api/consultancy/requests/me', {
        method: 'GET',
        credentials: 'same-origin',
        cache: 'no-store',
      });

      const payload = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          payload?.message || 'Unable to load your Consultancy applications.',
        );
      }

      setRequests(extractRequests(payload));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to load your applications.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRequests();
  }, [loadRequests]);

  async function startPayment(item: ConsultancyRequest) {
    if (payingId) return;

    setPayingId(item.uuid);
    setError('');

    try {
      const response = await fetch('/api/consultancy/payments/initiate', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({
          consultancy_request_uuid: item.uuid,
          provider: 'sslcommerz',
          idempotency_key: crypto.randomUUID(),
        }),
      });

      const payload = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          payload?.message || 'Unable to initiate Consultancy payment.',
        );
      }

      const redirectUrl = payload?.data?.redirect_url;

      if (typeof redirectUrl !== 'string' || !redirectUrl) {
        throw new Error('Payment gateway did not return a valid redirect URL.');
      }

      window.location.assign(redirectUrl);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to start payment. Please try again.',
      );
      setPayingId(null);
    }
  }

  return (
    <main className="mx-auto w-full max-w-5xl px-4 py-12">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-primary">
            GuidanceHub
          </p>
          <h1 className="mt-2 text-3xl font-bold">
            My Consultancy Applications
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Track application decisions and complete approved payments.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadRequests()}
          disabled={loading}
          className="rounded-lg border px-4 py-2 text-sm font-medium disabled:opacity-50"
        >
          {loading ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="mb-6 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive"
        >
          {error}
        </div>
      )}

      {loading ? (
        <p className="py-10 text-center text-muted-foreground">
          Loading your applications...
        </p>
      ) : requests.length === 0 ? (
        <div className="rounded-xl border p-8 text-center">
          <h2 className="text-lg font-semibold">No applications found</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Your submitted Consultancy applications will appear here.
          </p>
          <a
            href="/consultancy"
            className="mt-5 inline-flex rounded-lg bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground"
          >
            Explore Consultancy
          </a>
        </div>
      ) : (
        <div className="space-y-4">
          {requests.map((item) => {
            const paid = item.payment_type === 'paid';
            const canPay =
              paid &&
              item.status === 'awaiting_payment' &&
              ['unpaid', 'failed'].includes(item.payment_status ?? '');

            return (
              <article
                key={item.uuid}
                className="rounded-xl border p-5 shadow-sm"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-semibold">
                      {item.subject || item.service_title || item.service_name || 'Consultancy application'}
                    </h2>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Reference: {item.uuid}
                    </p>
                  </div>

                  <span className="rounded-full bg-muted px-3 py-1 text-xs font-semibold">
                    {item.status.replaceAll('_', ' ')}
                  </span>
                </div>

                <div className="mt-5 grid gap-3 sm:grid-cols-3">
                  <div>
                    <p className="text-xs text-muted-foreground">Payment type</p>
                    <p className="mt-1 font-medium capitalize">
                      {item.payment_type || 'Pending decision'}
                    </p>
                  </div>

                  <div>
                    <p className="text-xs text-muted-foreground">Approved amount</p>
                    <p className="mt-1 font-medium">
                      {paid
                        ? `${item.currency || 'BDT'} ${Number(item.approved_amount || 0).toFixed(2)}`
                        : 'Free / Not applicable'}
                    </p>
                  </div>

                  <div>
                    <p className="text-xs text-muted-foreground">Payment status</p>
                    <p className="mt-1 font-medium capitalize">
                      {(item.payment_status || 'not decided').replaceAll('_', ' ')}
                    </p>
                  </div>
                </div>

                {canPay && (
                  <div className="mt-5 border-t pt-4">
                    <p className="mb-3 text-sm text-muted-foreground">
                      Your application has been approved. Complete the payment
                      to start the Consultancy service.
                    </p>
                    <button
                      type="button"
                      onClick={() => void startPayment(item)}
                      disabled={payingId !== null}
                      className="rounded-lg bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      {payingId === item.uuid ? 'Connecting to payment...' : 'Pay Now'}
                    </button>
                  </div>
                )}

                {paid && item.payment_status === 'paid' && (
                  <p className="mt-4 text-sm font-medium text-[var(--status-success)]">
                    Payment verified. Your Consultancy service can proceed.
                  </p>
                )}
              </article>
            );
          })}
        </div>
      )}
    </main>
  );
}
