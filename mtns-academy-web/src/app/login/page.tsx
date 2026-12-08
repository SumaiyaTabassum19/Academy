"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";

type Step =
  | "password"
  | "code"
  | "awaiting-2fa"
  | "awaiting-otp"
  | "awaiting-activation";

function safeRedirect(value: string | null): string {
  if (value && value.startsWith("/") && !value.startsWith("//")) {
    return value;
  }
  return "/dashboard";
}

async function postAuth(path: string, body: Record<string, string>) {
  const response = await fetch(`/api/auth/${path}`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });

  const result = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      result?.detail?.message ??
      result?.detail ??
      result?.message ??
      result?.error ??
      "The request could not be completed.";
    throw new Error(
      typeof message === "string" ? message : "Please check your details and try again."
    );
  }

  return result;
}

async function verifySession(): Promise<boolean> {
  const response = await fetch("/api/auth/profile", {
    credentials: "include",
    cache: "no-store",
  });
  return response.ok;
}

export default function LoginPage() {
  const [step, setStep] = useState<Step>("password");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [redirectTo, setRedirectTo] = useState("/dashboard");

  const awaitingCode =
    step === "awaiting-2fa" ||
    step === "awaiting-otp" ||
    step === "awaiting-activation";

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setRedirectTo(safeRedirect(params.get("redirect")));

    const verificationEmail = params.get("email");
    if (verificationEmail) setEmail(verificationEmail);

    if (params.get("verify") === "account") {
      setStep("awaiting-activation");
      setNotice("Enter your registration verification code to activate your account.");
    }
  }, []);

  function reset(next: Step) {
    setStep(next);
    setCode("");
    setError("");
    setNotice("");
  }

  async function finishSignIn() {
    const authenticated = await verifySession();

    if (!authenticated) {
      throw new Error(
        "Verification completed, but your website session could not be confirmed. Please try again."
      );
    }

    window.location.assign(redirectTo);
  }

  async function submitPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setError("Enter a valid email address.");
      return;
    }

    if (!password) {
      setError("Password is required.");
      return;
    }

    setBusy(true);

    try {
      const result = await postAuth("login", { email, password });
      const data = result?.data ?? result;

      if (data?.two_factor_required) {
        setStep("awaiting-2fa");
        setNotice(`We emailed a verification code to ${email}.`);
        return;
      }

      await finishSignIn();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  }

  async function submitOtpRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setError("Enter a valid email address.");
      return;
    }

    setBusy(true);

    try {
      await postAuth("login/otp/request", { email });
      setStep("awaiting-otp");
      setNotice(`If an account exists for ${email}, a sign-in code is on its way.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not request a sign-in code.");
    } finally {
      setBusy(false);
    }
  }

  async function submitCode(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (!/^\d{4,8}$/.test(code)) {
      setError("Enter the numeric code from your email.");
      return;
    }

    setBusy(true);

    try {
      const path =
        step === "awaiting-activation"
          ? "activate/verify"
          : step === "awaiting-2fa"
            ? "2fa/verify"
            : "login/otp/verify";

      await postAuth(path, { email, code });
      await finishSignIn();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Code verification failed.");
    } finally {
      setBusy(false);
    }
  }

  const title =
    step === "awaiting-activation"
      ? "Verify your account"
      : step === "awaiting-2fa"
        ? "Two-factor verification"
        : step === "awaiting-otp"
          ? "Check your email"
          : "Welcome back";

  return (
    <main className="flex min-h-[75vh] items-center justify-center bg-gray-50 px-4 py-12">
      <div className="w-full max-w-md space-y-6">
        <header className="text-center">
          <Link href="/" className="text-3xl font-bold tracking-tight text-[#A14646]">
            MTNS Academy
          </Link>
          <p className="mt-2 text-sm text-gray-600">Sign in to your account</p>
        </header>

        <section className="rounded-2xl border border-gray-200 bg-white p-6 shadow-sm sm:p-8">
          <h1 className="text-xl font-semibold text-gray-900">{title}</h1>
          <p className="mt-2 text-sm text-gray-500">
            {step === "awaiting-activation"
              ? "Enter your registration verification code."
              : awaitingCode
                ? "Enter the verification code sent to your email."
                : step === "code"
                  ? "Sign in using a one-time email code."
                  : "Enter your credentials to continue."}
          </p>

          {notice && (
            <div role="status" className="mt-5 rounded-lg border border-blue-200 bg-blue-50 p-3 text-sm text-blue-800">
              {notice}
            </div>
          )}

          {error && (
            <div role="alert" className="mt-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          <form
            onSubmit={awaitingCode ? submitCode : step === "code" ? submitOtpRequest : submitPassword}
            className="mt-6 space-y-5"
          >
            {!awaitingCode && (
              <div>
                <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-gray-700">
                  Email
                </label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-[#A14646] focus:ring-2 focus:ring-[#A14646]/15"
                />
              </div>
            )}

            {step === "password" && (
              <div>
                <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-gray-700">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-[#A14646] focus:ring-2 focus:ring-[#A14646]/15"
                />
              </div>
            )}

            {awaitingCode && (
              <div>
                <label htmlFor="code" className="mb-1.5 block text-sm font-medium text-gray-700">
                  Verification code
                </label>
                <input
                  id="code"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={8}
                  required
                  value={code}
                  onChange={(event) => setCode(event.target.value.replace(/\D/g, ""))}
                  placeholder="123456"
                  className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm tracking-widest outline-none focus:border-[#A14646] focus:ring-2 focus:ring-[#A14646]/15"
                />
              </div>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-lg bg-[#A14646] px-4 py-3 text-sm font-semibold text-white transition hover:bg-[#873939] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {busy
                ? "Please wait..."
                : awaitingCode
                  ? step === "awaiting-activation" ? "Verify account" : "Verify and sign in"
                  : step === "code"
                    ? "Email me a code"
                    : "Sign in"}
            </button>
          </form>

          <div className="mt-5 flex flex-col items-center gap-3 text-sm">
            {step === "password" && (
              <button type="button" onClick={() => reset("code")} className="font-medium text-[#A14646] hover:underline">
                Sign in with an email code instead
              </button>
            )}

            {step === "code" && (
              <button type="button" onClick={() => reset("password")} className="font-medium text-[#A14646] hover:underline">
                Use a password instead
              </button>
            )}

            {awaitingCode && (
              <button
                type="button"
                onClick={() => reset(step === "awaiting-otp" ? "code" : "password")}
                className="text-gray-500 hover:underline"
              >
                Start over
              </button>
            )}

            {!awaitingCode && (
              <p className="text-gray-600">
                Don&apos;t have an account?{" "}
                <Link href={`/register?redirect=${encodeURIComponent(redirectTo)}`} className="font-semibold text-[#A14646] hover:underline">
                  Create one
                </Link>
              </p>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}