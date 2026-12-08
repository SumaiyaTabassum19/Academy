'use client';

import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';

type BookingDetail = {
  uuid: string;
  package_name?: string | null;
  instructor_name?: string | null;
  instructor_profile_slug?: string | null;
  start_time?: string | null;
  end_time?: string | null;
  duration_minutes?: number | null;
  session_mode?: string | null;
  price?: string | number | null;
  currency?: string | null;
  status: string;
  payment_flow: string;
  payment_status: string;
  created_at?: string | null;
  updated_at?: string | null;
  meeting_url?: string | null;
  venue_address?: string | null;
  payment_provider?: string | null;
  payment_amount?: string | number | null;
  payment_currency?: string | null;
  payment_transaction_id?: string | null;
  payment_reference?: string | null;
  payment_gateway_status?: string | null;
  payment_paid_at?: string | null;
  payment_created_at?: string | null;
};

function displayDate(value?: string | null) {
  if (!value) return 'Not available';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Not available' : date.toLocaleString();
}

function humanize(value?: string | null) {
  return value ? value.replaceAll('_', ' ') : 'Not available';
}

export default function CounselingBookingDetailsPage() {
  const params = useParams<{ uuid: string }>();
  const uuid = params.uuid;
  const [booking, setBooking] = useState<BookingDetail | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadBooking() {
      setLoading(true);
      setError('');

      try {
        const response = await fetch(
          `/api/counseling/bookings/me/${encodeURIComponent(uuid)}`,
          { method: 'GET', cache: 'no-store' },
        );
        const body = await response.json();

        if (!response.ok) {
          throw new Error(body?.message || body?.detail || 'Unable to load booking details.');
        }

        const data = body?.data ?? body;
        if (!data?.uuid) {
          throw new Error('Booking details were not returned.');
        }

        if (active) setBooking(data as BookingDetail);
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : 'Unable to load booking details.');
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    if (uuid) void loadBooking();
    return () => { active = false; };
  }, [uuid]);

  if (loading) {
    return <main className="mx-auto max-w-4xl px-4 py-12">Loading booking details...</main>;
  }

  if (error || !booking) {
    return (
      <main className="mx-auto max-w-4xl px-4 py-12">
        <a href="/counseling/book" className="text-sm text-primary underline">Back to bookings</a>
        <p className="mt-6 rounded-lg border border-border p-5 text-sm text-destructive">
          {error || 'Booking not found.'}
        </p>
      </main>
    );
  }

  const sessionAccessReady =
    booking.status === 'approved' &&
    ['paid', 'not_required'].includes(booking.payment_status);

  return (
    <main className="mx-auto max-w-4xl px-4 py-10">
      <a href="/counseling/book" className="text-sm font-medium text-primary underline underline-offset-4">
        ← Back to my bookings
      </a>

      <div className="mt-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm text-muted-foreground">Counseling booking</p>
          <h1 className="mt-1 text-3xl font-bold">{booking.package_name || 'Counseling session'}</h1>
          <p className="mt-2 text-xs text-muted-foreground break-all">Booking ID: {booking.uuid}</p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="rounded-full bg-muted px-3 py-2 font-semibold">{humanize(booking.status)}</span>
          <span className="rounded-full border border-border px-3 py-2">Payment: {humanize(booking.payment_status)}</span>
        </div>
      </div>

      <section className="mt-8 rounded-xl border border-border p-5">
        <h2 className="text-lg font-semibold">Session information</h2>
        <div className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
          <p><span className="text-muted-foreground">Instructor</span><br /><strong>{booking.instructor_name || 'Not available'}</strong></p>
          <p><span className="text-muted-foreground">Duration</span><br /><strong>{booking.duration_minutes ? `${booking.duration_minutes} minutes` : 'Not available'}</strong></p>
          <p><span className="text-muted-foreground">Start</span><br /><strong>{displayDate(booking.start_time)}</strong></p>
          <p><span className="text-muted-foreground">End</span><br /><strong>{displayDate(booking.end_time)}</strong></p>
          <p><span className="text-muted-foreground">Mode</span><br /><strong>{humanize(booking.session_mode)}</strong></p>
          <p><span className="text-muted-foreground">Fee</span><br /><strong>{booking.price != null ? `${booking.currency || 'BDT'} ${booking.price}` : 'Not available'}</strong></p>
        </div>
        {booking.instructor_profile_slug && (
          <a
            href={`/consultancy/${encodeURIComponent(booking.instructor_profile_slug)}`}
            className="mt-4 inline-block text-sm text-primary underline underline-offset-4"
          >
            View instructor profile
          </a>
        )}
      </section>

      <section className="mt-6 rounded-xl border border-border p-5">
        <h2 className="text-lg font-semibold">Session access</h2>
        {!sessionAccessReady ? (
          <p className="mt-3 text-sm text-muted-foreground">
            Meeting details will appear here after the booking is approved and payment requirements are cleared.
          </p>
        ) : booking.meeting_url ? (
          <a
            href={booking.meeting_url}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-3 inline-block break-all text-sm font-medium text-primary underline"
          >
            Join online session
          </a>
        ) : booking.venue_address ? (
          <p className="mt-3 text-sm">{booking.venue_address}</p>
        ) : (
          <p className="mt-3 text-sm text-muted-foreground">Session access details have not been added yet.</p>
        )}
      </section>

      <section className="mt-6 rounded-xl border border-border p-5">
        <h2 className="text-lg font-semibold">Payment information</h2>
        <div className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
          <p><span className="text-muted-foreground">Payment status</span><br /><strong>{humanize(booking.payment_status)}</strong></p>
          <p><span className="text-muted-foreground">Payment flow</span><br /><strong>{humanize(booking.payment_flow)}</strong></p>
          <p><span className="text-muted-foreground">Provider</span><br /><strong>{booking.payment_provider || 'Not available'}</strong></p>
          <p><span className="text-muted-foreground">Paid amount</span><br /><strong>{booking.payment_amount != null ? `${booking.payment_currency || 'BDT'} ${booking.payment_amount}` : 'Not available'}</strong></p>
          <p><span className="text-muted-foreground">Transaction ID</span><br /><strong className="break-all">{booking.payment_transaction_id || 'Not available'}</strong></p>
          <p><span className="text-muted-foreground">Payment reference</span><br /><strong className="break-all">{booking.payment_reference || 'Not available'}</strong></p>
          <p><span className="text-muted-foreground">Gateway status</span><br /><strong>{booking.payment_gateway_status || 'Not available'}</strong></p>
          <p><span className="text-muted-foreground">Payment date</span><br /><strong>{displayDate(booking.payment_paid_at || booking.payment_created_at)}</strong></p>
        </div>
      </section>

      <section className="mt-6 rounded-xl border border-border p-5">
        <h2 className="text-lg font-semibold">Booking timeline</h2>
        <ol className="mt-4 space-y-4 text-sm">
          <li className="border-l-2 border-primary pl-4">
            <strong>Booking submitted</strong>
            <p className="text-muted-foreground">{displayDate(booking.created_at)}</p>
          </li>
          <li className="border-l-2 border-border pl-4">
            <strong>Current booking status: {humanize(booking.status)}</strong>
            <p className="text-muted-foreground">Last updated: {displayDate(booking.updated_at)}</p>
          </li>
          <li className="border-l-2 border-border pl-4">
            <strong>Payment: {humanize(booking.payment_status)}</strong>
            <p className="text-muted-foreground">{displayDate(booking.payment_paid_at)}</p>
          </li>
        </ol>
      </section>
    </main>
  );
}
