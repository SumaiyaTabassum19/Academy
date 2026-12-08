'use client';

import { FormEvent, useEffect, useState } from 'react';

type Profile = {
  uuid: string;
  email: string;
  username: string;
  phone_number: string;
  first_name?: string | null;
  last_name?: string | null;
  status: string;
  created_at?: string | null;
  two_factor_enabled?: boolean;
};

function unwrap(body: unknown): Profile {
  if (body && typeof body === 'object' && 'data' in body) {
    return (body as { data: Profile }).data;
  }
  return body as Profile;
}

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [phone, setPhone] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [twoFactorSaving, setTwoFactorSaving] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [signedOut, setSignedOut] = useState(false);

  useEffect(() => {
    let active = true;

    fetch('/api/auth/profile', { cache: 'no-store' })
      .then(async response => {
        const body = await response.json();
        if (response.status === 401) {
          if (active) setSignedOut(true);
          return;
        }
        if (!response.ok) throw new Error(body.message ?? body.detail ?? 'Unable to load profile.');
        const user = unwrap(body);
        if (!active) return;
        setProfile(user);
        setFirstName(user.first_name ?? '');
        setLastName(user.last_name ?? '');
        setPhone(user.phone_number ?? '');
      })
      .catch(cause => {
        if (active) setError(cause instanceof Error ? cause.message : 'Unable to load profile.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => { active = false; };
  }, []);

  async function updateTwoFactor(enabled: boolean) {
    if (!profile) return;

    setTwoFactorSaving(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch('/api/auth/2fa', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled }),
      });

      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.message ?? body.detail ?? 'Unable to update two-factor authentication.');
      }

      const result = body && typeof body === 'object' && 'data' in body
        ? (body as { data: { two_factor_enabled?: boolean } }).data
        : body as { two_factor_enabled?: boolean };

      setProfile(current => current
        ? { ...current, two_factor_enabled: result.two_factor_enabled ?? enabled }
        : current
      );
      setMessage(
        (result.two_factor_enabled ?? enabled)
          ? 'Two-factor authentication is now enabled.'
          : 'Two-factor authentication is now disabled.'
      );
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to update two-factor authentication.');
    } finally {
      setTwoFactorSaving(false);
    }
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch('/api/auth/profile', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          first_name: firstName.trim() || null,
          last_name: lastName.trim() || null,
          phone_number: phone.trim(),
        }),
      });

      const body = await response.json();
      if (!response.ok) throw new Error(body.message ?? body.detail ?? 'Unable to update profile.');

      const updated = unwrap(body);
      setProfile(updated);
      setFirstName(updated.first_name ?? firstName);
      setLastName(updated.last_name ?? lastName);
      setPhone(updated.phone_number ?? phone);
      setMessage('Your profile has been updated.');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to update profile.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="mx-auto w-full max-w-4xl px-4 py-12 sm:px-6">
      <p className="text-sm font-medium text-primary">MTNS Academy Student Portal</p>
      <h1 className="mt-1 text-3xl font-semibold tracking-tight">My Profile</h1>
      <p className="mt-2 text-sm text-muted-foreground">Manage your account information.</p>

      {loading && <p className="mt-8 text-sm text-muted-foreground">Loading profile…</p>}
      {error && <p role="alert" className="mt-6 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm">{error}</p>}
      {message && <p role="status" className="mt-6 rounded-lg border border-border p-4 text-sm">{message}</p>}
      {signedOut && <p className="mt-8 rounded-lg border border-border p-5 text-sm">Please sign in to view your profile.</p>}

      {!loading && profile && (
        <div className="mt-8 grid gap-6 lg:grid-cols-[1fr_2fr]">
          <section className="rounded-xl border border-border bg-card p-6">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/10 text-2xl font-semibold text-primary">
              {(profile.first_name?.[0] ?? profile.username?.[0] ?? 'S').toUpperCase()}
            </div>
            <h2 className="mt-4 text-xl font-semibold">{[profile.first_name, profile.last_name].filter(Boolean).join(' ') || profile.username}</h2>
            <p className="mt-1 break-all text-sm text-muted-foreground">{profile.email}</p>
            <p className="mt-4 inline-flex rounded-full border border-border px-3 py-1 text-xs font-medium">{profile.status}</p>
            <dl className="mt-6 space-y-3 text-sm">
              <div><dt className="text-muted-foreground">Username</dt><dd className="mt-1 font-medium">{profile.username}</dd></div>
              <div><dt className="text-muted-foreground">Account ID</dt><dd className="mt-1 break-all font-medium">{profile.uuid}</dd></div>
            </dl>
          </section>

          <div className="space-y-6">
          <form onSubmit={save} className="rounded-xl border border-border bg-card p-6">
            <h2 className="text-lg font-semibold">Personal information</h2>
            <p className="mt-1 text-sm text-muted-foreground">Update your name and contact number.</p>

            <div className="mt-6 grid gap-5 sm:grid-cols-2">
              <label className="block text-sm font-medium">
                First name
                <input value={firstName} onChange={event => setFirstName(event.target.value)} className="mt-2 min-h-11 w-full rounded-lg border border-border bg-background px-3" />
              </label>
              <label className="block text-sm font-medium">
                Last name
                <input value={lastName} onChange={event => setLastName(event.target.value)} className="mt-2 min-h-11 w-full rounded-lg border border-border bg-background px-3" />
              </label>
              <label className="block text-sm font-medium sm:col-span-2">
                Phone number
                <input value={phone} onChange={event => setPhone(event.target.value)} className="mt-2 min-h-11 w-full rounded-lg border border-border bg-background px-3" />
              </label>
              <label className="block text-sm font-medium sm:col-span-2">
                Email address
                <input value={profile.email} readOnly className="mt-2 min-h-11 w-full rounded-lg border border-border bg-muted px-3 text-muted-foreground" />
              </label>
            </div>

            <button type="submit" disabled={saving} className="mt-6 inline-flex min-h-11 items-center justify-center rounded-lg bg-primary px-5 text-sm font-semibold text-primary-foreground disabled:opacity-60">
              {saving ? 'Saving…' : 'Save changes'}
            </button>
          </form>

          <section className="rounded-xl border border-border bg-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">Two-factor authentication</h2>
                <p className="mt-1 max-w-xl text-sm text-muted-foreground">
                  Add an extra layer of protection. When enabled, a verification code is sent to your email during sign-in.
                </p>
                <p className="mt-3 text-sm font-medium">
                  Status: {profile.two_factor_enabled ? 'Enabled' : 'Disabled'}
                </p>
              </div>
              <button
                type="button"
                disabled={twoFactorSaving}
                onClick={() => updateTwoFactor(!profile.two_factor_enabled)}
                className="inline-flex min-h-11 items-center justify-center rounded-lg border border-border px-5 text-sm font-semibold transition-colors hover:bg-muted disabled:opacity-60"
              >
                {twoFactorSaving
                  ? 'Updating…'
                  : profile.two_factor_enabled
                    ? 'Disable 2FA'
                    : 'Enable 2FA'}
              </button>
            </div>
          </section>
          </div>
        </div>
      )}
    </main>
  );
}
