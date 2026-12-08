'use client';

import { useRef, useState } from 'react';
import type { FormEvent } from 'react';

type Props = {
  courseSlug: string;
  courseName: string;
  totalPrice: string | null;
  currency: string | null;
};

type ApiResult<T> = {
  data?: T;
  message?: string;
  detail?: string;
};

const inputClass =
  'mt-1 w-full rounded-lg border border-border bg-background px-3 py-3 text-sm text-foreground outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20';

const labelClass = 'block text-sm font-medium text-foreground';

function getErrorMessage(body: ApiResult<unknown>, fallback: string) {
  if (typeof body.detail === 'string') return body.detail;
  if (typeof body.message === 'string') return body.message;
  return fallback;
}

export default function GuestCheckoutForm({
  courseSlug,
  courseName,
  totalPrice,
  currency,
}: Props) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const idempotencyKey = useRef<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setLoading(true);

    try {
      if (!idempotencyKey.current) {
        idempotencyKey.current = crypto.randomUUID();
      }

      const orderResponse = await fetch('/api/guest-course-orders', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Idempotency-Key': idempotencyKey.current,
        },
        body: JSON.stringify({
          course_slug: courseSlug,
          guest_name: name.trim(),
          guest_email: email.trim().toLowerCase(),
          guest_phone: phone.trim(),
        }),
        cache: 'no-store',
      });

      const orderBody = (await orderResponse.json()) as ApiResult<{
        order_uuid: string;
        course_name: string;
        amount: string | number;
        currency: string;
        status: string;
      }>;

      if (!orderResponse.ok || !orderBody.data?.order_uuid) {
        throw new Error(
          getErrorMessage(orderBody, 'Could not create your course order.'),
        );
      }

      window.sessionStorage.setItem(
        `mtns:guest-course-email:${orderBody.data.order_uuid}`,
        email.trim().toLowerCase(),
      );

      const checkoutResponse = await fetch(
        `/api/guest-course-orders/${encodeURIComponent(orderBody.data.order_uuid)}/checkout`,
        {
          method: 'POST',
          cache: 'no-store',
        },
      );

      const checkoutBody = (await checkoutResponse.json()) as ApiResult<{
        redirect_url: string;
      }>;

      if (!checkoutResponse.ok || !checkoutBody.data?.redirect_url) {
        throw new Error(
          getErrorMessage(checkoutBody, 'Could not start secure payment.'),
        );
      }

      window.location.assign(checkoutBody.data.redirect_url);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Something went wrong. Please try again.',
      );
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold">Your information</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Enter your details to continue as a guest. You do not need an account
          before payment.
        </p>
      </div>

      <label className={labelClass}>
        Full name
        <input
          className={inputClass}
          type="text"
          autoComplete="name"
          minLength={2}
          maxLength={255}
          required
          value={name}
          onChange={(event) => setName(event.target.value)}
          placeholder="Your full name"
        />
      </label>

      <label className={labelClass}>
        Email address
        <input
          className={inputClass}
          type="email"
          autoComplete="email"
          maxLength={320}
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          placeholder="you@example.com"
        />
        <span className="mt-1 block text-xs font-normal text-muted-foreground">
          Use an email address you can access. It will be verified before your
          course enrollment is linked to your account.
        </span>
      </label>

      <label className={labelClass}>
        Mobile number
        <input
          className={inputClass}
          type="tel"
          autoComplete="tel"
          minLength={7}
          maxLength={32}
          required
          value={phone}
          onChange={(event) => setPhone(event.target.value)}
          placeholder="+8801XXXXXXXXX"
        />
      </label>

      <div className="rounded-lg border border-border bg-muted/40 p-4">
        <p className="text-sm font-medium">Order summary</p>
        <div className="mt-2 flex items-start justify-between gap-4 text-sm">
          <span className="text-muted-foreground">{courseName}</span>
          {totalPrice && currency ? (
            <span className="shrink-0 font-semibold">
              {totalPrice} {currency}
            </span>
          ) : (
            <span className="text-xs text-muted-foreground">
              Final price confirmed by server
            </span>
          )}
        </div>
        <p className="mt-2 text-xs text-muted-foreground">
          The payable amount is calculated and confirmed by MTNS Academy
          before checkout.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive"
        >
          {error}
        </div>
      )}

      <button
        type="submit"
        disabled={loading}
        className="mtns-cta inline-flex w-full items-center justify-center rounded-md px-5 py-3 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-60"
      >
        {loading ? 'Preparing secure checkout...' : 'Continue to payment'}
      </button>

      <p className="text-center text-xs text-muted-foreground">
        You will be redirected to SSLCommerz secure payment gateway.
      </p>
    </form>
  );
}
