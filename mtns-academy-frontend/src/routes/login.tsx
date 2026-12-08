
import { createFileRoute, redirect, Link, useRouter } from '@tanstack/react-router';
import { useEffect, useState } from 'react';
import { toast } from 'sonner';

import { extractApiErrors, getApiErrorMessage } from '@/lib/api';
import {
  loginWithPassword,
  requestLoginOtp,
  verifyLoginOtp,
  verifyTwoFactor,
  verifyAccountActivation,
} from '@/lib/queries';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';


// Safe redirect destinations: dashboard-local paths and the configured public website.
function getSafeRedirectTarget(destination?: string): string | undefined {
  if (!destination) return undefined;

  if (destination.startsWith('/') && !destination.startsWith('//')) {
    return destination;
  }

  try {
    const target = new URL(destination);
    const configuredPublicUrl = import.meta.env.VITE_PUBLIC_WEB_URL as string | undefined;
    const allowedOrigins = new Set(['http://localhost:3000']);

    if (configuredPublicUrl) {
      allowedOrigins.add(new URL(configuredPublicUrl).origin);
    }

    if (
      (target.protocol === 'http:' || target.protocol === 'https:') &&
      allowedOrigins.has(target.origin)
    ) {
      return target.href;
    }
  } catch {
    return undefined;
  }

  return undefined;
}
export const Route = createFileRoute('/login')({
  validateSearch: (search: Record<string, unknown>) => ({
    redirect:
      typeof search.redirect === 'string'
        ? search.redirect
        : undefined,
    verify: search.verify === 'account' ? 'account' : undefined,
    email: typeof search.email === 'string' ? search.email : undefined,
    access: search.access === 'staff-only' ? 'staff-only' : undefined,
  }),

  beforeLoad: ({ context, search }) => {
    if (context.auth.isAuthenticated && search.access !== 'staff-only') {
      const destination = search.redirect;
      const safeDestination = getSafeRedirectTarget(destination);

      if (safeDestination) {
        if (safeDestination.startsWith('/')) return;
        throw redirect({ href: safeDestination });
      }

      throw redirect({ to: '/profile' });
    }
  },

  component: LoginPage,
});

type Step = 'password' | 'code' | 'awaiting-2fa' | 'awaiting-otp' | 'awaiting-activation';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function LoginPage() {
  const { auth } = Route.useRouteContext();
  const { redirect: redirectTo, verify, email: verificationEmail, access } = Route.useSearch();
  const router = useRouter();

  const [step, setStep] = useState<Step>(
    verify === 'account' ? 'awaiting-activation' : 'password',
  );
  const [email, setEmail] = useState(verificationEmail ?? '');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [rootError, setRootError] = useState('');
  const [notice, setNotice] = useState(
    verify === 'account'
      ? 'Enter your registration verification code. Use the same code from any channel where you received it.'
      : '',
  );
  const [busy, setBusy] = useState(false);


  useEffect(() => {
    if (verify === 'account') {
      setStep('awaiting-activation');
      setEmail(verificationEmail ?? '');
      setCode('');
      setRootError('');
      setNotice(
        'Enter your registration verification code. Use the same code from any channel where you received it.',
      );
    }
  }, [verify, verificationEmail]);
  function reset(next: Step) {
    setStep(next);
    setCode('');
    setRootError('');
    setNotice('');
  }

  async function signIn(access: string, refresh: string) {
    auth.login(access, refresh);

    // Wait until the public website has an authenticated session.
    const publicWebUrl = (
      import.meta.env.VITE_PUBLIC_WEB_URL ?? 'http://localhost:3000'
    ).replace(/\/+$/, '');

    const bridgeResponse = await fetch(
      `${publicWebUrl}/api/auth/session-bridge`,
      {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          access_token: access,
          refresh_token: refresh,
        }),
        cache: 'no-store',
      },
    );

    if (!bridgeResponse.ok) {
      throw new Error(
        'Sign-in succeeded, but website session synchronization failed. Please try again.',
      );
    }

    toast.success('Welcome back!');

    const safeDestination = getSafeRedirectTarget(redirectTo);

    if (safeDestination) {
      window.location.assign(safeDestination);
      return;
    }

    await router.navigate({ to: '/profile' });
  }
  function fail(err: unknown) {
    const fieldErrors = extractApiErrors(err);
    setRootError(
      fieldErrors.root ??
        fieldErrors.email ??
        getApiErrorMessage(err),
    );
  }

  async function submitPassword(e: React.FormEvent) {
    e.preventDefault();

    if (!EMAIL_RE.test(email)) {
      return setRootError('Enter a valid email address.');
    }

    if (!password) {
      return setRootError('Password is required.');
    }

    setBusy(true);
    setRootError('');

    try {
      const result = await loginWithPassword(email, password);

      if (
        result.two_factor_required ||
        !result.access_token ||
        !result.refresh_token
      ) {
        setStep('awaiting-2fa');
        setNotice(`We emailed a verification code to ${email}.`);
      } else {
        await signIn(result.access_token, result.refresh_token);
      }
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  }

  async function submitOtpRequest(e: React.FormEvent) {
    e.preventDefault();

    if (!EMAIL_RE.test(email)) {
      return setRootError('Enter a valid email address.');
    }

    setBusy(true);
    setRootError('');

    try {
      await requestLoginOtp(email);

      setStep('awaiting-otp');
      setNotice(
        `If an account exists for ${email}, a sign-in code is on its way.`,
      );
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  }

  async function submitCode(e: React.FormEvent) {
    e.preventDefault();

    if (!/^\d{4,8}$/.test(code)) {
      return setRootError('Enter the numeric code from your email.');
    }

    setBusy(true);
    setRootError('');

    try {
      const tokens =
        step === 'awaiting-activation'
          ? await verifyAccountActivation(email, code)
          : step === 'awaiting-2fa'
            ? await verifyTwoFactor(email, code)
            : await verifyLoginOtp(email, code);

      if (!tokens.access_token || !tokens.refresh_token) {
        throw new Error('Verification completed but sign-in tokens were not returned.');
      }

      await signIn(tokens.access_token, tokens.refresh_token);
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  }

  const awaitingCode =
    step === 'awaiting-2fa' ||
    step === 'awaiting-otp' ||
    step === 'awaiting-activation';

  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4 py-12">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-1">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">
            Mtns Academy
          </h1>
          <p className="text-sm text-muted-foreground">
            Sign in to your account
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-xl">
              {step === 'awaiting-activation'
                ? 'Verify your account'
                : step === 'awaiting-2fa'
                  ? 'Two-factor verification'
                  : step === 'awaiting-otp'
                    ? 'Check your email'
                    : 'Welcome back'}
            </CardTitle>

            <CardDescription>
              {step === 'awaiting-activation'
                ? 'Enter your registration verification code. It expires in 5 minutes.'
                : awaitingCode
                  ? 'Enter the code we sent you. It expires in 5 minutes.'
                  : step === 'code'
                    ? 'We will email you a one-time sign-in code â€” no password needed.'
                    : 'Enter your credentials to continue'}
            </CardDescription>
          </CardHeader>

          <form
            onSubmit={
              awaitingCode
                ? submitCode
                : step === 'code'
                  ? submitOtpRequest
                  : submitPassword
            }
            noValidate
          >
            <CardContent className="space-y-4">
              {access === 'staff-only' && (
                <Alert variant="destructive">
                  <AlertDescription>
                    This dashboard is for Admin, Superadmin and authorized staff only.
                    Your account does not currently have staff dashboard access.
                    Student services are available on the public website.
                  </AlertDescription>
                </Alert>
              )}

              {rootError && (
                <Alert variant="destructive">
                  <AlertDescription>{rootError}</AlertDescription>
                </Alert>
              )}

              {notice && !rootError && (
                <Alert>
                  <AlertDescription>{notice}</AlertDescription>
                </Alert>
              )}

              {!awaitingCode && (
                <div className="space-y-1.5">
                  <Label htmlFor="email">Email</Label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="you@example.com"
                    autoComplete="email"
                    value={email}
                    onChange={e => setEmail(e.target.value)}
                  />
                </div>
              )}

              {step === 'password' && (
                <div className="space-y-1.5">
                  <Label htmlFor="password">Password</Label>
                  <Input
                    id="password"
                    type="password"
                    placeholder="Enter Your Password"
                    autoComplete="current-password"
                    value={password}
                    onChange={e => setPassword(e.target.value)}
                  />
                </div>
              )}

              {awaitingCode && (
                <div className="space-y-1.5">
                  <Label htmlFor="code">Verification code</Label>
                  <Input
                    id="code"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    placeholder="123456"
                    maxLength={8}
                    value={code}
                    onChange={e =>
                      setCode(e.target.value.replace(/\D/g, ''))
                    }
                  />
                </div>
              )}
            </CardContent>

            <CardFooter className="flex-col gap-3">
              <Button
                type="submit"
                className="w-full"
                disabled={busy}
              >
                {busy
                  ? 'Please wait.'
                  : awaitingCode
                    ? step === 'awaiting-activation' ? 'Verify account' : 'Verify and sign in'
                    : step === 'code'
                      ? 'Email me a code'
                      : 'Sign in'}
              </Button>

              {step === 'password' && (
                <button
                  type="button"
                  className="text-sm text-primary font-medium hover:underline"
                  onClick={() => reset('code')}
                >
                  Sign in with an email code instead
                </button>
              )}

              {step === 'code' && (
                <button
                  type="button"
                  className="text-sm text-primary font-medium hover:underline"
                  onClick={() => reset('password')}
                >
                  Use a password instead
                </button>
              )}

              {awaitingCode && (
                <button
                  type="button"
                  className="text-sm text-muted-foreground hover:underline"
                  onClick={() =>
                    reset(
                      step === 'awaiting-2fa' || step === 'awaiting-activation'
                        ? 'password'
                        : 'code',
                    )
                  }
                >
                  Start over
                </button>
              )}

              {!awaitingCode && (
                <p className="text-sm text-muted-foreground">
                  Don't have an account?{' '}
                  <Link
                    to="/register"
                    search={{ redirect: redirectTo }}
                    className="text-primary font-medium hover:underline"
                  >
                    Create one
                  </Link>
                </p>
              )}
            </CardFooter>
          </form>
        </Card>
      </div>
    </div>
  );
}


