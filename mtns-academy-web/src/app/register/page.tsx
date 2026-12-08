"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";

type Fields = {
  first_name: string;
  last_name: string;
  username: string;
  email: string;
  phone_number: string;
  password: string;
  password2: string;
  whatsapp_opt_in: boolean;
};

const initialFields: Fields = {
  first_name: "",
  last_name: "",
  username: "",
  email: "",
  phone_number: "",
  password: "",
  password2: "",
  whatsapp_opt_in: false,
};

const inputClass =
  "w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-[#A14646] focus:ring-2 focus:ring-[#A14646]/15";

export default function RegisterPage() {
  const [values, setValues] = useState<Fields>(initialFields);
  const [errors, setErrors] = useState<Partial<Record<keyof Fields, string>>>({});
  const [rootError, setRootError] = useState("");
  const [busy, setBusy] = useState(false);
  const [redirectTo, setRedirectTo] = useState("/dashboard");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const destination = params.get("redirect");

    if (destination?.startsWith("/") && !destination.startsWith("//")) {
      setRedirectTo(destination);
    }

    const match = window.location.hash.match(/(?:^#|&)guest-email=([^&]*)/);

    if (match) {
      try {
        const guestEmail = decodeURIComponent(match[1]);
        if (guestEmail) {
          setValues((current) => ({ ...current, email: guestEmail }));
        }
      } catch {
        // Ignore invalid URL fragment.
      }

      window.history.replaceState(
        null,
        "",
        `${window.location.pathname}${window.location.search}`
      );
    }
  }, []);

  function update<K extends keyof Fields>(key: K, value: Fields[K]) {
    setValues((current) => ({ ...current, [key]: value }));
    setErrors((current) => ({ ...current, [key]: undefined }));
  }

  function validate(): boolean {
    const next: Partial<Record<keyof Fields, string>> = {};

    if (!values.first_name.trim()) next.first_name = "First name is required.";
    if (!values.last_name.trim()) next.last_name = "Last name is required.";
    if (!values.username.trim()) next.username = "Username is required.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) {
      next.email = "Enter a valid email address.";
    }
    if (!/^\+[1-9]\d{1,14}$/.test(values.phone_number)) {
      next.phone_number = "Use E.164 format, e.g. +8801XXXXXXXXX.";
    }
    if (values.password.length < 8) {
      next.password = "Password must contain at least 8 characters.";
    } else if (!/[A-Z]/.test(values.password)) {
      next.password = "Password must include an uppercase letter.";
    } else if (!/[^a-zA-Z0-9]/.test(values.password)) {
      next.password = "Password must include a special character.";
    }
    if (!values.password2) {
      next.password2 = "Please confirm your password.";
    } else if (values.password !== values.password2) {
      next.password2 = "Passwords do not match.";
    }

    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRootError("");

    if (!validate()) return;

    setBusy(true);

    try {
      const response = await fetch("/api/auth/register", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(values),
        cache: "no-store",
      });

      const result = await response.json().catch(() => ({}));

      if (!response.ok) {
        const detail = result?.detail;
        const message =
          typeof detail === "string"
            ? detail
            : detail?.message ?? result?.message ?? result?.error;

        if (detail && typeof detail === "object") {
          const fieldNames: (keyof Fields)[] = [
            "email",
            "username",
            "phone_number",
            "password",
            "first_name",
            "last_name",
          ];

          const mapped: Partial<Record<keyof Fields, string>> = {};
          for (const field of fieldNames) {
            const fieldMessage = detail[field];
            if (typeof fieldMessage === "string") mapped[field] = fieldMessage;
          }

          if (Object.keys(mapped).length) {
            setErrors((current) => ({ ...current, ...mapped }));
          }
        }

        throw new Error(
          typeof message === "string"
            ? message
            : "Account registration failed. Please check your information."
        );
      }

      const query = new URLSearchParams({
        verify: "account",
        email: values.email,
        redirect: redirectTo,
      });

      window.location.assign(`/login?${query.toString()}`);
    } catch (err) {
      setRootError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setBusy(false);
    }
  }

  function field(
    name: keyof Fields,
    label: string,
    placeholder: string,
    type = "text",
    autoComplete?: string
  ) {
    return (
      <div>
        <label htmlFor={name} className="mb-1.5 block text-sm font-medium text-gray-700">
          {label}
        </label>
        <input
          id={name}
          type={type}
          autoComplete={autoComplete}
          value={values[name] as string}
          onChange={(event) => update(name, event.target.value as Fields[typeof name])}
          placeholder={placeholder}
          className={inputClass}
          aria-invalid={!!errors[name]}
        />
        {errors[name] && <p className="mt-1 text-xs text-red-600">{errors[name]}</p>}
      </div>
    );
  }

  return (
    <main className="flex min-h-[75vh] items-center justify-center bg-gray-50 px-4 py-12">
      <div className="w-full max-w-lg space-y-6">
        <header className="text-center">
          <Link href="/" className="text-3xl font-bold tracking-tight text-[#A14646]">
            MTNS Academy
          </Link>
          <p className="mt-2 text-sm text-gray-600">Create your student account</p>
        </header>

        <section className="rounded-2xl border border-gray-200 bg-white p-6 shadow-sm sm:p-8">
          <h1 className="text-xl font-semibold text-gray-900">Get started</h1>
          <p className="mt-2 text-sm text-gray-500">
            Fill in your details to create an account.
          </p>

          {rootError && (
            <div role="alert" className="mt-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {rootError}
            </div>
          )}

          <form onSubmit={submit} noValidate className="mt-6 space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {field("first_name", "First name", "First name", "text", "given-name")}
              {field("last_name", "Last name", "Last name", "text", "family-name")}
            </div>

            {field("username", "Username", "Choose a username", "text", "username")}
            {field("email", "Email", "you@example.com", "email", "email")}
            {field("phone_number", "Phone number", "+8801XXXXXXXXX", "tel", "tel")}

            <p className="-mt-2 text-xs text-gray-500">
              Phone number must use international E.164 format.
            </p>

            <div className="rounded-lg border border-gray-200 p-4">
              <label className="flex cursor-pointer items-start gap-3">
                <input
                  type="checkbox"
                  checked={values.whatsapp_opt_in}
                  onChange={(event) => update("whatsapp_opt_in", event.target.checked)}
                  className="mt-1 h-4 w-4 accent-[#A14646]"
                />
                <span className="text-sm text-gray-700">
                  <span className="font-medium">
                    I agree to receive WhatsApp messages (optional).
                  </span>
                  <span className="mt-1 block text-xs leading-5 text-gray-500">
                    MTNS Academy may contact me about my account, applications,
                    service updates and verification when WhatsApp messaging becomes
                    available. I can withdraw this consent from my profile.
                  </span>
                </span>
              </label>
            </div>

            {field("password", "Password", "Create a password", "password", "new-password")}
            <p className="-mt-2 text-xs text-gray-500">
              Minimum 8 characters, including an uppercase letter and a special character.
            </p>
            {field("password2", "Confirm password", "Re-enter your password", "password", "new-password")}

            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-lg bg-[#A14646] px-4 py-3 text-sm font-semibold text-white transition hover:bg-[#873939] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {busy ? "Creating account..." : "Create account"}
            </button>
          </form>

          <p className="mt-5 text-center text-sm text-gray-600">
            Already have an account?{" "}
            <Link
              href={`/login?redirect=${encodeURIComponent(redirectTo)}`}
              className="font-semibold text-[#A14646] hover:underline"
            >
              Sign in
            </Link>
          </p>
        </section>
      </div>
    </main>
  );
}