'use client';

import { useCallback, useEffect, useState } from 'react';

type ApiEnvelope<T> = {
  data?: T;
  message?: string;
  detail?: string;
};

type Slot = {
  uuid: string;
  instructor_id: number;
  instructor_name?: string | null;
  instructor_profile_slug?: string | null;
  start_time: string;
  end_time: string;
  status: string;
  is_booked?: boolean;
  package_name?: string | null;
  duration_minutes?: number | null;
  price?: string | null;
  currency?: string | null;
  session_mode?: string;
  meeting_url?: string | null;
  venue_address?: string | null;
  payment_flow?: string;
};

type Booking = {
  uuid: string;
  slot_id: number;
  student_id: number;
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
};

type Paginated<T> = {
  items: T[];
  total: number;
  offset: number;
  limit: number;
};

async function api<T>(
  path: string,
  method: 'GET' | 'POST' = 'GET',
  body?: unknown,
): Promise<T> {
  const response = await fetch(`/api/counseling/${path}`, {
    method,
    headers: {
      Accept: 'application/json',
      ...(body ? { 'Content-Type': 'application/json' } : {}),
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
    cache: 'no-store',
  });

  const result = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      result?.detail ||
      result?.message ||
      result?.errors?.[0]?.message ||
      `Request failed (${response.status})`;

    throw new Error(
      typeof message === 'string' ? message : 'Request failed.',
    );
  }

  return result as T;
}

function formatDate(value: string) {
  return new Date(value).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  });
}

function money(price?: string | null, currency?: string | null) {
  const amount = Number(price ?? 0);

  if (!Number.isFinite(amount) || amount <= 0) {
    return 'Free';
  }

  return `${currency || 'BDT'} ${amount.toLocaleString()}`;
}

export default function CounselingBooking() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [signedIn, setSignedIn] = useState(false);
  const [checkingSession, setCheckingSession] = useState(true);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [userRoles, setUserRoles] = useState<string[]>([]);

  const isStudent = userRoles.includes('student');
  const isInstructor = userRoles.includes('instructor');
  const isAdmin = userRoles.includes('admin') || userRoles.includes('superadmin');
  const canTestBooking = isInstructor || isAdmin;
  const [loading, setLoading] = useState(false);
  const [activeAction, setActiveAction] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');

    try {
      const rolesResponse = await fetch('/api/auth/me/roles', {
        cache: 'no-store',
        headers: { Accept: 'application/json' },
      });

      if (!rolesResponse.ok) {
        throw new Error('Unable to verify your account role. Please sign in again.');
      }

      const rolesResult = await rolesResponse.json();
      const roles = rolesResult?.data?.roles ?? rolesResult?.roles ?? [];
      const normalizedRoles = Array.isArray(roles)
        ? roles.filter((role): role is string => typeof role === 'string')
        : [];

      setUserRoles(normalizedRoles);
      const isStudent = normalizedRoles.includes('student');

      const slotResult = await api<ApiEnvelope<Paginated<Slot>>>('slots');
      setSlots(slotResult.data?.items ?? []);

      if (isStudent) {
        const bookingResult = await api<ApiEnvelope<Paginated<Booking>>>('bookings/me');
        setBookings(bookingResult.data?.items ?? []);
      } else {
        setBookings([]);
      }
    } catch (err) {
      if (err instanceof Error && err.message.toLowerCase().includes('sign in')) {
        setSignedIn(false);
      }
      setError(err instanceof Error ? err.message : 'Unable to load bookings.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let alive = true;

    fetch('/api/auth/profile', { cache: 'no-store' })
      .then((response) => {
        if (alive && response.ok) {
          setSignedIn(true);
        }
      })
      .catch(() => {})
      .finally(() => {
        if (alive) setCheckingSession(false);
      });

    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    if (signedIn) {
      void loadData();
    }
  }, [signedIn, loadData]);

  async function signIn(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setNotice('');
    setActiveAction('login');

    try {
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
        setNotice('Two-factor verification is required for this account. Please complete your verification before booking.');
        return;
      }

      setPassword('');
      setSignedIn(true);
      setNotice('Successfully signed in.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to sign in.');
    } finally {
      setActiveAction('');
    }
  }

  async function bookSlot(slot: Slot) {
    if (!userRoles.includes('student')) {
      setError('Only student accounts can create counselling bookings.');
      return;
    }

    setError('');
    setNotice('');
    setActiveAction(slot.uuid);

    try {
      const result = await api<ApiEnvelope<Booking>>(
        'bookings',
        'POST',
        { slot_uuid: slot.uuid },
      );

      const booking = result.data;

      if (!booking?.uuid) {
        throw new Error('Booking was created but the server response was incomplete.');
      }

      if (Number(slot.price ?? 0) > 0 && slot.payment_flow === 'payment_first') {
        const payment = await api<ApiEnvelope<{
          payment_uuid: string;
          redirect_url: string;
        }>>('payments', 'POST', {
          counseling_booking_uuid: booking.uuid,
          enrollment_uuid: null,
          provider: 'sslcommerz',
          idempotency_key: crypto.randomUUID(),
        });

        if (!payment.data?.redirect_url) {
          throw new Error('Payment was created, but the gateway redirect URL was missing.');
        }

        window.location.assign(payment.data.redirect_url);
        return;
      }

      setNotice(
        Number(slot.price ?? 0) <= 0
          ? 'Your free counselling booking has been submitted.'
          : 'Your booking request has been submitted. Payment will be available after instructor approval.',
      );

      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to book this slot.');
    } finally {
      setActiveAction('');
    }
  }

  function testBookingFlow(slot: Slot) {
    if (!canTestBooking) {
      setError('This test is available only to Instructor, Admin and Superadmin accounts.');
      return;
    }

    setError('');
    setNotice('');
    setActiveAction(slot.uuid);

    try {
      if (slot.status !== 'open') {
        throw new Error('Only open slots can pass the booking flow test.');
      }

      const start = new Date(slot.start_time);
      const end = new Date(slot.end_time);

      if (!Number.isFinite(start.getTime()) || !Number.isFinite(end.getTime())) {
        throw new Error('Invalid slot start or end date.');
      }

      if (start.getTime() <= Date.now()) {
        throw new Error('This slot is not in the future.');
      }

      if (end.getTime() <= start.getTime()) {
        throw new Error('Slot end time must be after start time.');
      }

      const duration = Number(slot.duration_minutes);
      if (!Number.isFinite(duration) || duration <= 0) {
        throw new Error('Slot duration must be a positive number.');
      }

      const actualDuration = Math.round(
        (end.getTime() - start.getTime()) / 60000,
      );

      if (actualDuration !== duration) {
        throw new Error(
          `Duration mismatch: configured ${duration} minutes, actual ${actualDuration} minutes.`,
        );
      }

      const mode = (slot.session_mode || '').toLowerCase();

      if (mode === 'online') {
        if (!slot.meeting_url?.trim()) {
          throw new Error('Online slot is missing its meeting URL.');
        }

        let meetingUrl: URL;
        try {
          meetingUrl = new URL(slot.meeting_url);
        } catch {
          throw new Error('Meeting URL is not a valid URL.');
        }

        if (!['http:', 'https:'].includes(meetingUrl.protocol)) {
          throw new Error('Meeting URL must use HTTP or HTTPS.');
        }
      } else if (mode === 'offline') {
        if (!slot.venue_address?.trim()) {
          throw new Error('Offline slot is missing its venue address.');
        }
      } else {
        throw new Error('Session mode must be Online or Offline.');
      }

      const price = Number(slot.price ?? 0);

      if (!Number.isFinite(price) || price < 0) {
        throw new Error('Slot price must be zero or a positive amount.');
      }

      if (
        price > 0 &&
        !['approval_first', 'payment_first'].includes(slot.payment_flow || '')
      ) {
        throw new Error('Paid slot has an invalid payment flow configuration.');
      }

      setNotice(
        `Test passed: ${mode} slot, ${duration} minutes, ${
          price > 0 ? `${slot.currency || 'BDT'} ${price}` : 'Free'
        }, ${
          price > 0 ? slot.payment_flow?.replaceAll('_', ' ') : 'no payment required'
        }. No booking, payment or notification was created.`,
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Booking flow test failed.',
      );
    } finally {
      setActiveAction('');
    }
  }

  async function payForBooking(booking: Booking) {
    setError('');
    setNotice('');
    setActiveAction(booking.uuid);

    try {
      const payment = await api<ApiEnvelope<{
        payment_uuid: string;
        redirect_url: string;
      }>>('payments', 'POST', {
        counseling_booking_uuid: booking.uuid,
        enrollment_uuid: null,
        provider: 'sslcommerz',
        idempotency_key: crypto.randomUUID(),
      });

      if (!payment.data?.redirect_url) {
        throw new Error('Payment redirect URL was not returned.');
      }

      window.location.assign(payment.data.redirect_url);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start payment.');
    } finally {
      setActiveAction('');
    }
  }

  async function signOut() {
    setError('');
    try {
      await fetch('/api/auth/logout', { method: 'POST' });
    } finally {
      setSignedIn(false);
      setSlots([]);
      setBookings([]);
      setUserRoles([]);
      setNotice('You have signed out.');
    }
  }

  if (checkingSession) {
    return <main className="mx-auto max-w-5xl px-4 py-16">Checking your session...</main>;
  }

  return (
    <section id="available-slots" className="mt-14 scroll-mt-24 min-w-0 rounded-3xl border border-border bg-card p-4 shadow-sm sm:p-8">
<header className="mt-5">
        <h1 className="break-words text-2xl font-bold tracking-tight sm:text-3xl">Choose your counselling session</h1>
        <p className="mt-2 text-muted-foreground">
          Explore the available sessions, choose a suitable time and manage your counselling bookings.
        </p>
      </header>

      {error && (
        <div role="alert" className="mt-6 rounded-lg border border-destructive/50 bg-destructive/10 p-4 text-sm text-foreground">
          {error}
        </div>
      )}

      {notice && (
        <div role="status" className="mt-6 rounded-lg border border-border bg-muted p-4 text-sm">
          {notice}
        </div>
      )}

      {!signedIn ? (
        <section className="mt-8 max-w-md rounded-xl border border-border bg-card p-6">
          <h2 className="text-xl font-semibold">Student sign in</h2>
          <form onSubmit={signIn} className="mt-5 space-y-4">
            <div>
              <label htmlFor="email" className="mb-1 block text-sm font-medium">Email</label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2"
              />
            </div>
            <div>
              <label htmlFor="password" className="mb-1 block text-sm font-medium">Password</label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2"
              />
            </div>
            <button
              type="submit"
              disabled={activeAction === 'login'}
              className="w-full rounded-lg bg-primary px-4 py-2.5 font-medium text-primary-foreground disabled:opacity-60"
            >
              {activeAction === 'login' ? 'Signing in...' : 'Sign in'}
            </button>
          </form>
          <p className="mt-4 text-xs text-muted-foreground">
            Your sign-in tokens are stored in secure HttpOnly cookies.
          </p>
        </section>
      ) : (
        <>
          <div className="mt-7 flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-muted-foreground">You are signed in.</p>
            <div className="flex gap-3">
              <button
                onClick={() => void loadData()}
                className="rounded-lg border border-border px-4 py-2 text-sm"
                disabled={loading}
              >
                Refresh
              </button>
              <button
                onClick={() => void signOut()}
                className="rounded-lg border border-border px-4 py-2 text-sm"
              >
                Sign out
              </button>
            </div>
          </div>

          <section className="mt-8">
            <h2 className="text-2xl font-semibold">Available slots</h2>
            {loading && <p className="mt-4 text-sm text-muted-foreground">Loading slots...</p>}

            {!loading && slots.length === 0 && (
              <p className="mt-4 rounded-lg border border-border p-5 text-sm text-muted-foreground">
                No open counselling slots are available right now. Please check again later.
              </p>
            )}

            <div className="mt-4 grid gap-4 md:grid-cols-2">
              {slots.map((slot) => (
                <article key={slot.uuid} className="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-5">
                  <div className="flex items-start justify-between gap-3">
                    <h3 className="font-semibold">
                      {slot.package_name || 'Counselling session'}
                    </h3>
                    <span className="rounded-full bg-muted px-3 py-1 text-xs">
                      {slot.session_mode || 'online'}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap items-center gap-4 rounded-lg bg-muted/50 px-3 py-2">
                    <p className="text-sm text-muted-foreground">
                      Instructor:{" "}
                      <span className="font-semibold text-foreground">
                        {slot.instructor_name || `Instructor #${slot.instructor_id}`}
                      </span>
                    </p>
                    {slot.instructor_profile_slug && (
                      <a
                        href={`/consultancy/${encodeURIComponent(slot.instructor_profile_slug)}`}
                        className="shrink-0 rounded-md border border-primary px-3 py-1.5 text-xs font-semibold text-primary transition-colors hover:bg-primary hover:text-primary-foreground"
                      >
                        View Profile
                      </a>
                    )}
                  </div>
                  <p className="mt-3 text-sm">{formatDate(slot.start_time)}</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Ends {formatDate(slot.end_time)}
                  </p>
                  {slot.duration_minutes && (
                    <p className="mt-2 text-sm text-muted-foreground">
                      Duration: {slot.duration_minutes} minutes
                    </p>
                  )}
                  <p className="mt-3 font-semibold">
                    {money(slot.price, slot.currency)}
                  </p>
                  {slot.session_mode === 'offline' && slot.venue_address && (
                    <p className="mt-2 text-sm text-muted-foreground">{slot.venue_address}</p>
                  )}
                  {isStudent && (slot.is_booked || slot.status !== 'open') && (
                    <p className="mt-4 rounded-lg bg-muted px-3 py-2 text-sm font-semibold text-muted-foreground">
                      Booked / Unavailable
                    </p>
                  )}
                  {isStudent && slot.status === 'open' && slot.is_booked !== true && (
                    <button
                      onClick={() => void bookSlot(slot)}
                      disabled={activeAction === slot.uuid}
                      className="mt-5 w-full rounded-lg bg-primary px-4 py-2.5 font-medium text-primary-foreground disabled:opacity-60"
                    >
                      {activeAction === slot.uuid ? 'Booking...' : 'Book this slot'}
                    </button>
                  )}

                  {canTestBooking && (
                    <button
                      onClick={() => testBookingFlow(slot)}
                      disabled={activeAction === slot.uuid || slot.status !== 'open'}
                      className="mt-5 w-full rounded-lg border border-primary px-4 py-2.5 font-medium text-primary disabled:opacity-60"
                      title={slot.status !== 'open' ? 'Only open slots can be tested' : 'Runs a local validation only'}
                    >
                      {activeAction === slot.uuid
                        ? 'Testing...'
                        : slot.status === 'open'
                          ? 'Test Booking Flow'
                          : 'Only open slots can be tested'}
                    </button>
                  )}
                </article>
              ))}
            </div>
          </section>

          {isStudent && (
          <section className="mt-12">
            <h2 className="text-2xl font-semibold">My bookings</h2>
            {bookings.length === 0 ? (
              <p className="mt-4 rounded-lg border border-border p-5 text-sm text-muted-foreground">
                You have not made any counselling bookings yet.
              </p>
            ) : (
              <div className="mt-4 space-y-3">
                {bookings.map((booking) => (
                  <article key={booking.uuid} className="rounded-xl border border-border bg-card p-5 shadow-sm">
                    <div className="flex flex-wrap items-start justify-between gap-4">
                      <div className="min-w-0">
                        <h3 className="text-lg font-semibold">
                          {booking.package_name || 'Counseling session'}
                        </h3>
                        <p className="mt-1 text-xs text-muted-foreground">
                          Booking #{booking.uuid.slice(0, 8)}
                        </p>
                        <p className="mt-3 text-sm">
                          Instructor: <span className="font-medium">{booking.instructor_name || 'Instructor details unavailable'}</span>
                          {booking.instructor_profile_slug && (
                            <a
                              href={`/consultancy/${encodeURIComponent(booking.instructor_profile_slug)}`}
                              className="ml-3 text-primary underline underline-offset-4"
                            >
                              View profile
                            </a>
                          )}
                        </p>
                      </div>
                      <div className="flex flex-wrap gap-2 text-xs">
                        <span className="rounded-full bg-muted px-3 py-1 font-medium">
                          {booking.status.replaceAll('_', ' ')}
                        </span>
                        <span className="rounded-full border border-border px-3 py-1">
                          Payment: {booking.payment_status.replaceAll('_', ' ')}
                        </span>
                      </div>
                    </div>

                    <div className="mt-4 grid gap-3 rounded-lg bg-muted/40 p-4 text-sm sm:grid-cols-2">
                      <p>
                        <span className="text-muted-foreground">Date & time</span><br />
                        <span className="font-medium">
                          {booking.start_time
                            ? new Date(booking.start_time).toLocaleString()
                            : 'Not available'}
                        </span>
                      </p>
                      <p>
                        <span className="text-muted-foreground">Duration</span><br />
                        <span className="font-medium">
                          {booking.duration_minutes ? `${booking.duration_minutes} minutes` : '—'}
                        </span>
                      </p>
                      <p>
                        <span className="text-muted-foreground">Session mode</span><br />
                        <span className="font-medium">
                          {booking.session_mode?.replaceAll('_', ' ') || '—'}
                        </span>
                      </p>
                      <p>
                        <span className="text-muted-foreground">Session fee</span><br />
                        <span className="font-medium">
                          {booking.price != null
                            ? `${booking.currency || 'BDT'} ${booking.price}`
                            : '—'}
                        </span>
                      </p>
                    </div>

                    <div className="mt-4 flex flex-wrap items-center gap-3">
                      <a
                        href={`/counseling/bookings/${encodeURIComponent(booking.uuid)}`}
                        className="rounded-lg border border-primary px-4 py-2.5 text-sm font-medium text-primary transition-colors hover:bg-primary/5"
                      >
                        View details
                      </a>
                      {booking.status === 'approved' &&
                        booking.payment_status === 'unpaid' && (
                          <button
                            onClick={() => void payForBooking(booking)}
                            disabled={activeAction === booking.uuid}
                            className="rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground disabled:opacity-60"
                          >
                            {activeAction === booking.uuid ? 'Starting payment...' : 'Pay now'}
                          </button>
                        )}
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
          )}
        </>
      )}
    </section>
  );
}
