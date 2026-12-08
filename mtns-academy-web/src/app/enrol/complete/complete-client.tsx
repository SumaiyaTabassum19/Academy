'use client';

import { useEffect, useState } from 'react';

type Props = {
  orderUuid: string;
  paymentResult: string;
};

type ClaimResponse = {
  data?: {
    course_name: string;
    enrollment_status: string;
    payment_status: string;
    enrollment_uuid: string;
  };
  message?: string;
  detail?: string;
};

export default function CompleteClient({
  orderUuid,
  paymentResult,
}: Props) {
  const [claimState, setClaimState] = useState<
    'checking' | 'claimed' | 'login_required' | 'failed'
  >('checking');
  const [message, setMessage] = useState('');
  const [guestEmail, setGuestEmail] = useState('');

  useEffect(() => {
    if (!orderUuid) return;

    try {
      const savedEmail = window.sessionStorage.getItem(
        `mtns:guest-course-email:${orderUuid}`,
      );

      if (savedEmail) setGuestEmail(savedEmail);
    } catch {
      // Registration can still proceed with manual email entry.
    }
  }, [orderUuid]);

  const publicSiteUrl =
    process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000';
  const dashboardUrl =
    process.env.NEXT_PUBLIC_DASHBOARD_URL ?? 'http://localhost:5173';

  const returnUrl =
    `${publicSiteUrl}/enrol/complete?order=${encodeURIComponent(orderUuid)}&payment_result=success`;

  const loginUrl =
    `${dashboardUrl}/login?redirect=${encodeURIComponent(returnUrl)}`;

  const registerUrl =
    `${dashboardUrl}/register?redirect=${encodeURIComponent(returnUrl)}` +
    (guestEmail
      ? `#guest-email=${encodeURIComponent(guestEmail)}`
      : '');

  useEffect(() => {
    if (!orderUuid || paymentResult !== 'success') {
      setClaimState('failed');
      setMessage(
        paymentResult === 'cancelled'
          ? 'The payment process was cancelled. No course enrollment has been created.'
          : paymentResult === 'pending'
            ? 'Your payment is still being processed. Please check again later.'
            : 'Payment was not completed. Please contact support if money was deducted.',
      );
      return;
    }

    let active = true;

    async function claimOrder() {
      try {
        const response = await fetch(
          `/api/guest-course-orders/${encodeURIComponent(orderUuid)}/claim`,
          {
            method: 'POST',
            cache: 'no-store',
            credentials: 'same-origin',
          },
        );

        const body = (await response.json()) as ClaimResponse;

        if (!active) return;

        if (response.ok && body.data?.enrollment_uuid) {
          setClaimState('claimed');
          setMessage(
            `Your payment is verified and ${body.data.course_name} is linked to your student account.`,
          );
          return;
        }

        if (response.status === 401 || response.status === 403) {
          setClaimState('login_required');
          setMessage(
            'Your payment return was received. Sign in or create an account using the same email address used at guest checkout, then return here to claim your course.',
          );
          return;
        }

        setClaimState('failed');
        setMessage(
          body.detail ||
            body.message ||
            'We could not complete the enrollment claim. Please sign in with the guest checkout email or contact support.',
        );
      } catch {
        if (!active) return;
        setClaimState('failed');
        setMessage(
          'We could not contact the enrollment service. Please try again.',
        );
      }
    }

    void claimOrder();

    return () => {
      active = false;
    };
  }, [orderUuid, paymentResult]);

  return (
    <main className="mx-auto w-full max-w-2xl px-4 py-16 sm:px-6">
      <section className="rounded-[--radius-DEFAULT] border border-border bg-card p-6 text-center sm:p-10">
        <p className="text-sm font-medium text-muted-foreground">
          MTNS Academy
        </p>

        <h1 className="mt-3 text-2xl font-semibold sm:text-3xl">
          {claimState === 'checking'
            ? 'Checking your payment and enrollment...'
            : claimState === 'claimed'
              ? 'Course enrollment completed'
              : paymentResult === 'success'
                ? 'Payment received'
                : 'Payment status'}
        </h1>

        <p className="mt-4 text-sm leading-7 text-muted-foreground">
          {message || 'Please wait while we check your enrollment.'}
        </p>

        {orderUuid && (
          <p className="mt-4 break-all text-xs text-muted-foreground">
            Order reference: {orderUuid}
          </p>
        )}

        {claimState === 'login_required' && (
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <a
              href={loginUrl}
              className="mtns-cta inline-flex items-center justify-center rounded-md px-5 py-3 text-sm font-semibold"
            >
              Sign in to claim course
            </a>
            <a
              href={registerUrl}
              className="mtns-cta mtns-cta--outline inline-flex items-center justify-center rounded-md px-5 py-3 text-sm font-semibold"
            >
              Create student account
            </a>
          </div>
        )}

        {claimState === 'claimed' && (
          <div className="mt-8">
            <a
              href={`${process.env.NEXT_PUBLIC_DASHBOARD_URL ?? 'http://localhost:5173'}/my-courses`}
              className="mtns-cta inline-flex items-center justify-center rounded-md px-5 py-3 text-sm font-semibold"
            >
              Go to My Courses
            </a>
          </div>
        )}

        {claimState === 'failed' && paymentResult === 'success' && (
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <a
              href={loginUrl}
              className="mtns-cta inline-flex items-center justify-center rounded-md px-5 py-3 text-sm font-semibold"
            >
              Sign in and retry
            </a>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="mtns-cta mtns-cta--outline rounded-md px-5 py-3 text-sm font-semibold"
            >
              Try again
            </button>
          </div>
        )}

        <div className="mt-8">
          <a href="/courses" className="text-sm text-muted-foreground underline">
            Browse courses
          </a>
        </div>
      </section>
    </main>
  );
}
