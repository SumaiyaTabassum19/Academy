'use client';

import { useCallback, useEffect, useState } from 'react';

type UserSession = {
  uuid: string;
  device_label: string | null;
  user_agent: string | null;
  ip_address: string | null;
  last_active_at: string | null;
  created_at: string | null;
  expires_at: string | null;
  revoked_at: string | null;
  revoked_reason: string | null;
  is_current: boolean;
};

function unwrapSessions(body: unknown): UserSession[] {
  if (!body || typeof body !== 'object') return [];
  const root = body as {
    data?: { items?: UserSession[] };
    items?: UserSession[];
  };
  return root.data?.items ?? root.items ?? [];
}

function relativeTime(value: string | null) {
  if (!value) return 'Unknown';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Unknown';

  const seconds = Math.max(0, Math.round((Date.now() - date.getTime()) / 1000));
  if (seconds < 60) return 'Just now';
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} minute${minutes === 1 ? '' : 's'} ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} hour${hours === 1 ? '' : 's'} ago`;
  const days = Math.round(hours / 24);
  return `${days} day${days === 1 ? '' : 's'} ago`;
}

function isMobile(session: UserSession) {
  return /android|iphone|ipad|mobile/i.test(session.user_agent ?? '');
}

export default function SecurityDevicesPage() {
  const [sessions, setSessions] = useState<UserSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState<UserSession | null>(null);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    setError('');

    try {
      const response = await fetch('/api/sessions/me', { cache: 'no-store' });
      const body = await response.json();

      if (response.status === 401) {
        window.location.assign('/login?redirect=%2Fsecurity-devices');
        return;
      }

      if (!response.ok) {
        throw new Error(body.message ?? body.detail ?? 'Unable to load your devices.');
      }

      setSessions(unwrapSessions(body));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to load your devices.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  async function revokeDevice(session: UserSession) {
    setBusy(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch(`/api/sessions/me/${encodeURIComponent(session.uuid)}`, {
        method: 'DELETE',
      });
      const body = await response.json();

      if (!response.ok) {
        throw new Error(body.message ?? body.detail ?? 'Unable to sign out this device.');
      }

      setPending(null);
      setMessage(`Signed out of ${session.device_label ?? 'that device'}.`);
      await loadSessions();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to sign out this device.');
    } finally {
      setBusy(false);
    }
  }

  async function revokeOthers() {
    setBusy(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch('/api/sessions/me/revoke-others', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}',
      });
      const body = await response.json();

      if (!response.ok) {
        throw new Error(body.message ?? body.detail ?? 'Unable to sign out other devices.');
      }

      const result = body?.data ?? body;
      const count = Number(result.revoked_count ?? 0);
      setMessage(
        count === 0
          ? 'No other devices were signed in.'
          : `Signed out of ${count} other device${count === 1 ? '' : 's'}.`
      );
      await loadSessions();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to sign out other devices.');
    } finally {
      setBusy(false);
    }
  }

  const otherSessions = sessions.filter(session => !session.is_current);

  return (
    <main className="mx-auto w-full max-w-4xl px-4 py-8 sm:px-6">
      <p className="text-sm font-medium text-primary">MTNS Academy Student Portal</p>
      <h1 className="mt-1 text-3xl font-semibold tracking-tight">Security &amp; Devices</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Review where your account is signed in. Sign out of devices you do not recognise.
      </p>

      {error && (
        <p role="alert" className="mt-6 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm">
          {error}
        </p>
      )}
      {message && (
        <p role="status" className="mt-6 rounded-lg border border-border p-4 text-sm">
          {message}
        </p>
      )}

      <section className="mt-8 rounded-xl border border-border bg-card p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold">Your active sessions</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {sessions.length} device session{sessions.length === 1 ? '' : 's'} found
            </p>
          </div>
          <button
            type="button"
            onClick={revokeOthers}
            disabled={loading || busy || otherSessions.length === 0}
            className="min-h-10 rounded-lg border border-border px-4 text-sm font-semibold hover:bg-muted disabled:cursor-not-allowed disabled:opacity-50"
          >
            {busy ? 'Please wait…' : 'Sign out everywhere else'}
          </button>
        </div>

        {loading && <p className="mt-6 text-sm text-muted-foreground">Loading devices…</p>}

        {!loading && !error && sessions.length === 0 && (
          <p className="mt-6 rounded-lg bg-muted/50 p-5 text-sm text-muted-foreground">
            No active device sessions were found.
          </p>
        )}

        <div className="mt-5 space-y-3">
          {sessions.map(session => (
            <article
              key={session.uuid}
              className={`flex flex-col gap-4 rounded-xl border p-4 sm:flex-row sm:items-center ${
                session.is_current ? 'border-primary/40 bg-primary/5' : 'border-border'
              }`}
            >
              <div className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-muted text-xl" aria-hidden="true">
                {isMobile(session) ? '📱' : '💻'}
              </div>

              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-semibold">
                    {session.device_label ?? 'Unknown device'}
                  </h3>
                  {session.is_current && (
                    <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">
                      This device
                    </span>
                  )}
                </div>
                <p className="mt-1 break-all text-sm text-muted-foreground">
                  {session.ip_address ?? 'Unknown IP'} · Active {relativeTime(session.last_active_at)}
                </p>
                {session.created_at && (
                  <p className="mt-1 text-xs text-muted-foreground">
                    Signed in {new Date(session.created_at).toLocaleString()}
                  </p>
                )}
                {session.user_agent && (
                  <p className="mt-1 break-all text-xs text-muted-foreground">
                    {session.user_agent}
                  </p>
                )}
              </div>

              <button
                type="button"
                disabled={session.is_current || busy}
                onClick={() => setPending(session)}
                title={session.is_current ? 'Use Logout to end this session' : 'Sign out this device'}
                className="min-h-10 shrink-0 rounded-lg border border-destructive/30 px-4 text-sm font-semibold text-destructive hover:bg-destructive/10 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Sign out
              </button>
            </article>
          ))}
        </div>
      </section>

      {pending && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="revoke-title"
            className="w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-xl"
          >
            <h2 id="revoke-title" className="text-lg font-semibold">Sign out this device?</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              {pending.device_label ?? 'This device'} will be signed out immediately and will need to sign in again.
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                disabled={busy}
                onClick={() => setPending(null)}
                className="min-h-10 rounded-lg border border-border px-4 text-sm font-semibold hover:bg-muted"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void revokeDevice(pending)}
                className="min-h-10 rounded-lg bg-destructive px-4 text-sm font-semibold text-white disabled:opacity-50"
              >
                {busy ? 'Signing out…' : 'Confirm sign out'}
              </button>
            </div>
          </section>
        </div>
      )}
    </main>
  );
}