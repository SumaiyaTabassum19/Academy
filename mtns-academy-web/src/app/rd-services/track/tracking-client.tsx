'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { Badge, Button, Container } from '@/components/ui';

type Quotation = {
  uuid: string;
  version: number;
  total_amount: string;
  advance_amount: string;
  final_amount: string;
  currency: string;
  validity_date: string | null;
  terms: string | null;
  proposal_scope: string | null;
  estimated_duration: string | null;
  status: string;
  accepted_at: string | null;
};

type Payment = {
  uuid: string;
  payment_stage: 'advance' | 'final';
  amount: string;
  currency: string;
  payment_status: string;
  paid_at: string | null;
};

type TrackingData = {
  request: {
    uuid: string;
    name: string;
    service: string;
    project_title: string;
    status: string;
  };
  quotation: Quotation;
  payments: Payment[];
  tracking_expires_at: string | null;
};

function money(amount: string, currency: string) {
  return new Intl.NumberFormat('en-BD', {
    style: 'currency',
    currency: currency || 'BDT',
    maximumFractionDigits: 2,
  }).format(Number(amount));
}

function dateLabel(value: string | null) {
  if (!value) return 'Not specified';
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString('en-BD', { dateStyle: 'medium', timeStyle: 'short' });
}

function errorMessage(body: unknown, fallback: string) {
  if (body && typeof body === 'object') {
    const item = body as { detail?: unknown; message?: unknown };
    if (typeof item.detail === 'string') return item.detail;
    if (typeof item.message === 'string') return item.message;
  }
  return fallback;
}

export default function RDServiceTrackingClient({ token }: { token: string }) {
  const [activeToken, setActiveToken] = useState(token);
  const [data, setData] = useState<TrackingData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionError, setActionError] = useState('');
  const [accepting, setAccepting] = useState(false);
  const [paying, setPaying] = useState<'advance' | 'final' | null>(null);
  const [deliverables, setDeliverables] = useState<any[]>([]);
  const [deliverableLoginRequired, setDeliverableLoginRequired] = useState(false);

  useEffect(() => {
    const storageKey = 'mtns_rd_service_tracking_token';

    if (token) {
      sessionStorage.setItem(storageKey, token);
      setActiveToken(token);
    } else {
      setActiveToken(sessionStorage.getItem(storageKey) || '');
    }
  }, [token]);

  const loadTracking = useCallback(async () => {
    if (!activeToken) {
      setError('The tracking link is incomplete. Please use the full link shared by MTNS Academy.');
      setLoading(false);
      return;
    }

    setLoading(true);
    setError('');
    try {
      const response = await fetch(
        `/api/rd-services/track/${encodeURIComponent(activeToken)}`,
        { cache: 'no-store' },
      );
      const body = await response.json();
      if (!response.ok) throw new Error(errorMessage(body, 'Could not load tracking details.'));
      const result = body.data ?? body;
      setData(result as TrackingData);
      setDeliverables([]);
      setDeliverableLoginRequired(false);
      if (result?.request?.uuid) {
        try {
          const deliveryResponse = await fetch(
            `/api/rd-services/requests/${encodeURIComponent(result.request.uuid)}/deliverables`,
            { cache: 'no-store', credentials: 'same-origin' },
          );
          if (deliveryResponse.status === 401 || deliveryResponse.status === 403) {
            setDeliverableLoginRequired(true);
          } else if (deliveryResponse.ok) {
            const deliveryBody = await deliveryResponse.json();
            setDeliverables(deliveryBody.data?.items ?? deliveryBody.items ?? []);
          }
        } catch {
          setDeliverables([]);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load tracking details.');
    } finally {
      setLoading(false);
    }
  }, [activeToken]);

  useEffect(() => {
    void loadTracking();
  }, [loadTracking]);

  async function acceptQuotation() {
    setAccepting(true);
    setActionError('');
    try {
      const response = await fetch(
        `/api/rd-services/track/${encodeURIComponent(activeToken)}`,
        { method: 'POST' },
      );
      const body = await response.json();
      if (!response.ok) throw new Error(errorMessage(body, 'Unable to accept this quotation.'));
      await loadTracking();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Unable to accept this quotation.');
    } finally {
      setAccepting(false);
    }
  }

  async function initiatePayment(stage: 'advance' | 'final') {
    setPaying(stage);
    setActionError('');
    try {
      if (!activeToken) {
        throw new Error('Your tracking session has expired. Please reopen the original tracking link.');
      }

      sessionStorage.setItem('mtns_rd_service_tracking_token', activeToken);

      const response = await fetch('/api/rd-services/payments/initiate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tracking_token: activeToken, payment_stage: stage }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(errorMessage(body, 'Unable to initiate payment.'));
      const checkoutUrl = body?.data?.redirect_url ?? body?.redirect_url;
      if (!checkoutUrl) throw new Error('The payment gateway did not return a checkout link.');
      window.location.assign(checkoutUrl);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Unable to initiate payment.');
      setPaying(null);
    }
  }

  if (loading) {
    return (
      <Container className="py-16">
        <div className="mx-auto max-w-3xl rounded-xl border border-border p-8 text-center">
          <p className="text-muted-foreground">Loading your project quotation...</p>
        </div>
      </Container>
    );
  }

  if (error || !data) {
    return (
      <Container className="py-16">
        <div className="mx-auto min-w-0 max-w-3xl rounded-xl border border-border bg-card p-4 sm:p-8">
          <Badge>Project tracking</Badge>
          <h1 className="mt-4 text-2xl font-semibold">Tracking link unavailable</h1>
          <p className="mt-3 text-sm leading-7 text-muted-foreground">
            {error || 'The tracking information could not be found.'}
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => void loadTracking()}
              className="inline-flex items-center justify-center rounded-md border border-border px-5 py-3 text-sm font-semibold hover:bg-muted"
            >
              Try again
            </button>
            <Button href="/rd-services/request">Contact MTNS Academy</Button>
          </div>
        </div>
      </Container>
    );
  }

  const { request, quotation, payments } = data;
  const advancePaid = payments.some(item => item.payment_stage === 'advance' && item.payment_status === 'succeeded');
  const finalPaid = payments.some(item => item.payment_stage === 'final' && item.payment_status === 'succeeded');
  const canAccept = quotation.status === 'sent';
  const accepted = quotation.status === 'accepted';
  const isFreeService =
    Number(quotation.total_amount) <= 0 &&
    Number(quotation.advance_amount) <= 0 &&
    Number(quotation.final_amount) <= 0;
  const canPayAdvance =
    accepted && !isFreeService && Number(quotation.advance_amount) > 0 && !advancePaid;
  const canPayFinal =
    accepted && !isFreeService && advancePaid &&
    Number(quotation.final_amount) > 0 && !finalPaid;

  return (
    <Container className="py-10 sm:py-14">
      <div className="mx-auto max-w-3xl">
        <div className="mb-8">
          <Link href="/rd-services" className="text-sm text-primary hover:underline">
            R&D Services
          </Link>
          <Badge>Secure customer portal</Badge>
          <h1 className="mt-4 break-words text-2xl font-semibold tracking-tight sm:text-3xl lg:text-4xl">
            Project quotation & payment
          </h1>
          <p className="mt-3 leading-7 text-muted-foreground">
            Review your project quotation, accept the proposed terms and complete payments securely.
          </p>
        </div>

        <section className="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-sm text-muted-foreground">Project</p>
              <h2 className="mt-1 text-xl font-semibold">{request.project_title}</h2>
              <p className="mt-1 text-sm text-muted-foreground">{request.service}</p>
            </div>
            <Badge>{request.status.replaceAll('_', ' ')}</Badge>
          </div>
          <div className="mt-6 grid gap-4 border-t border-border pt-5 sm:grid-cols-2">
            <div>
              <p className="text-xs text-muted-foreground">Customer</p>
              <p className="mt-1 font-medium">{request.name}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Quotation status</p>
              <p className="mt-1 font-medium capitalize">{quotation.status}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Quotation version</p>
              <p className="mt-1 font-medium">Version {quotation.version}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Valid until</p>
              <p className="mt-1 font-medium">{dateLabel(quotation.validity_date)}</p>
            </div>
          </div>
        </section>

        <section className="mt-5 min-w-0 rounded-xl border border-border bg-card p-4 sm:p-8">
          <h2 className="text-xl font-semibold">Quotation summary</h2>
          <div className="mt-5 space-y-4">
            <div className="flex justify-between gap-4">
              <span className="text-muted-foreground">Total project cost</span>
              <strong>{money(quotation.total_amount, quotation.currency)}</strong>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-muted-foreground">Advance payment</span>
              <strong>{money(quotation.advance_amount, quotation.currency)}</strong>
            </div>
            <div className="flex justify-between gap-4 border-t border-border pt-4">
              <span className="text-muted-foreground">Final payment</span>
              <strong>{money(quotation.final_amount, quotation.currency)}</strong>
            </div>
          </div>
          {quotation.proposal_scope && (
            <div className="mt-6 border-t border-border pt-5">
              <h3 className="font-semibold">Proposal scope & deliverables</h3>
              <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-muted-foreground">
                {quotation.proposal_scope}
              </p>
            </div>
          )}
          {quotation.estimated_duration && (
            <p className="mt-4 text-sm text-muted-foreground">
              Estimated duration: <strong>{quotation.estimated_duration}</strong>
            </p>
          )}
          {quotation.terms && (
            <div className="mt-6 border-t border-border pt-5">
              <h3 className="font-semibold">Terms & conditions</h3>
              <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-muted-foreground">
                {quotation.terms}
              </p>
            </div>
          )}
          {canAccept && (
            <div className="mt-6 border-t border-border pt-5">
              <p className="text-sm leading-6 text-muted-foreground">
                By accepting, you confirm that you have reviewed and agree to this quotation and its terms.
              </p>
              <button
                type="button"
                className="mt-4 inline-flex items-center justify-center rounded-md bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground disabled:cursor-not-allowed disabled:opacity-60"
                onClick={acceptQuotation}
                disabled={accepting}
              >
                {accepting ? 'Accepting...' : 'Accept quotation'}
              </button>
            </div>
          )}
          {accepted && (
            <div className="mt-6 rounded-lg border border-border bg-muted/30 p-4">
              <p className="font-medium">Quotation accepted</p>
              <p className="mt-1 text-sm text-muted-foreground">
                You can now proceed with the applicable payment stage.
              </p>
            </div>
          )}
          {!canAccept && !accepted && (
            <p className="mt-6 border-t border-border pt-5 text-sm text-muted-foreground">
              This quotation is {quotation.status.replaceAll('_', ' ')} and cannot currently be accepted.
            </p>
          )}
        </section>

        <section className="mt-5 min-w-0 rounded-xl border border-border bg-card p-4 sm:p-8">
          <h2 className="text-xl font-semibold">Payment progress</h2>
          {isFreeService ? (
            <div className="mt-5 rounded-lg border border-border bg-muted/30 p-5">
              <p className="font-semibold">Free Service — No Payment Required</p>
              <p className="mt-2 text-sm text-muted-foreground">
                Your service has no payment obligation. No payment transaction or gateway checkout is required.
              </p>
              <div className="mt-4 flex justify-between border-t border-border pt-4">
                <span className="text-sm text-muted-foreground">Payable balance</span>
                <strong>{money('0.00', quotation.currency)}</strong>
              </div>
            </div>
          ) : (
            <>
          <div className="mt-5 space-y-3">
            {(['advance', 'final'] as const).map(stage => {
              const payment = payments.find(item => item.payment_stage === stage);
              const amount = stage === 'advance' ? quotation.advance_amount : quotation.final_amount;
              return (
                <div key={stage} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-4">
                  <div>
                    <p className="font-medium capitalize">{stage} payment</p>
                    <p className="mt-1 text-sm text-muted-foreground">{money(amount, quotation.currency)}</p>
                    {payment?.paid_at && (
                      <p className="mt-1 text-xs text-muted-foreground">Paid {dateLabel(payment.paid_at)}</p>
                    )}
                  </div>
                  <Badge>{payment?.payment_status ?? 'not started'}</Badge>
                </div>
              );
            })}
          </div>

          {canPayAdvance && (
            <button
              type="button"
              className="mt-5 inline-flex items-center justify-center rounded-md bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground disabled:cursor-not-allowed disabled:opacity-60"
              onClick={() => void initiatePayment('advance')}
              disabled={paying !== null}
            >
              {paying === 'advance' ? 'Connecting to payment...' : `Pay advance: ${money(quotation.advance_amount, quotation.currency)}`}
            </button>
          )}
          {canPayFinal && (
            <button
              type="button"
              className="mt-5 inline-flex items-center justify-center rounded-md bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground disabled:cursor-not-allowed disabled:opacity-60"
              onClick={() => void initiatePayment('final')}
              disabled={paying !== null}
            >
              {paying === 'final' ? 'Connecting to payment...' : `Pay final amount: ${money(quotation.final_amount, quotation.currency)}`}
            </button>
          )}
          {accepted && advancePaid && Number(quotation.final_amount) === 0 && (
            <p className="mt-5 text-sm text-muted-foreground">The quotation has no remaining final payment.</p>
          )}
          {advancePaid && finalPaid && (
            <p className="mt-5 font-medium">All quotation payments are complete. Thank you.</p>
          )}
          {!accepted && (
            <p className="mt-5 text-sm text-muted-foreground">
              Payment options become available after the quotation is accepted.
            </p>
          )}
            </>
          )}
        </section>

        <section className="mt-6 rounded-xl border p-5">
          <h2 className="text-lg font-semibold">Service Deliverables</h2>
          {deliverableLoginRequired ? (
            <p className="mt-3 text-sm text-muted-foreground">
              Please <a className="font-medium underline" href="/login">sign in</a> with your account to view and download your deliverables.
            </p>
          ) : deliverables.length > 0 ? (
            <div className="mt-4 space-y-3">
              {deliverables.map((item) => (
                <div key={item.uuid} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-3">
                  <div>
                    <p className="font-medium">{item.title}</p>
                    {item.description && <p className="mt-1 text-sm text-muted-foreground">{item.description}</p>}
                    <p className="mt-1 text-xs text-muted-foreground">Ready for delivery</p>
                  </div>
                  <a
                    className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground"
                    href={"/api/rd-services/deliverables/" + item.uuid + "/download"}
                  >
                    Download
                  </a>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-sm text-muted-foreground">
              No deliverables are ready for delivery yet. They will appear here after approval and completion of any required payment.
            </p>
          )}
        </section>
        {actionError && (
          <p role="alert" className="mt-5 rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive">
            {actionError}
          </p>
        )}

        <p className="mt-6 text-xs leading-6 text-muted-foreground">
          This is a private tracking link. Please do not share it publicly. For assistance, contact MTNS Academy through the R&D Services request page.
        </p>
      </div>
    </Container>
  );
}





