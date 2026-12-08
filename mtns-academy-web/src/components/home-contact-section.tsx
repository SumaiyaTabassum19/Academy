'use client';

import { useState, type FormEvent } from 'react';
import Image from 'next/image';

export function HomeContactSection() {
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{
    type: 'success' | 'error';
    message: string;
  } | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;

    const form = event.currentTarget;
    const formData = new FormData(form);

    setSubmitting(true);
    setFeedback(null);

    try {
      const response = await fetch('/api/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: formData.get('name'),
          email: formData.get('email'),
          message: formData.get('message'),
        }),
      });

      const result = await response.json().catch(() => null);

      if (!response.ok) {
        throw new Error(
          result?.message || 'Your message could not be sent. Please try again.',
        );
      }

      form.reset();
      setFeedback({
        type: 'success',
        message: result?.message || 'Your message has been sent successfully.',
      });
    } catch (error) {
      setFeedback({
        type: 'error',
        message:
          error instanceof Error
            ? error.message
            : 'Unable to send your message. Please try again.',
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section id="contact" className="bg-background px-4">
      <div className="mx-auto grid max-w-6xl items-stretch gap-8 lg:grid-cols-2 lg:gap-10">
        <div className="py-12 sm:py-20">
        <div className="mb-5 text-center">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Contact Us
          </h2>
          <p className="mt-3 text-muted-foreground">
            Have a question? Send us a message.
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-5 rounded-2xl border border-border bg-card p-6 shadow-sm sm:p-8"
        >
          <div>
            <label htmlFor="contact-name" className="mb-2 block text-sm font-medium text-foreground">
              Name
            </label>
            <input
              id="contact-name"
              name="name"
              type="text"
              required
              minLength={2}
              maxLength={160}
              autoComplete="name"
              placeholder="Your name"
              className="w-full rounded-lg border border-border bg-background px-2 py-2 text-foreground outline-none transition placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-primary/20"
            />
          </div>

          <div>
            <label htmlFor="contact-email" className="mb-2 block text-sm font-medium text-foreground">
              Phone Number
            </label>
            <input
              id="contact-phone"
              name="phone"
              type="text"
              required
              minLength={10}
              maxLength={10}
              autoComplete="tel"
              placeholder="Your phone number"
              className="w-full rounded-lg border border-border bg-background px-2 py-2 text-foreground outline-none transition placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-primary/20"
            />
          </div>

          <div>
            <label htmlFor="contact-email" className="mb-2 block text-sm font-medium text-foreground">
              Email
            </label>
            <input
              id="contact-email"
              name="email"
              type="email"
              required
              maxLength={255}
              autoComplete="email"
              placeholder="you@example.com"
              className="w-full rounded-lg border border-border bg-background px-2 py-2 text-foreground outline-none transition placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-primary/20"
            />
          </div>

          <div>
            <label htmlFor="contact-message" className="mb-2 block text-sm font-medium text-foreground">
              Message
            </label>
            <textarea
              id="contact-message"
              name="message"
              required
              minLength={5}
              maxLength={5000}
              rows={6}
              placeholder="Write your message..."
              className="w-full resize-y rounded-lg border border-border bg-background px-2 py-2 text-foreground outline-none transition placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-primary/20"
            />
          </div>

          {feedback && (
            <p
              role="status"
              aria-live="polite"
              className={`text-sm ${
                feedback.type === 'success' ? 'text-green-600' : 'text-red-600'
              }`}
            >
              {feedback.message}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="mtns-service-cta inline-flex items-center justify-center rounded-lg px-6 py-3 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? 'Sending...' : 'Submit'}
          </button>
        </form>
        </div>

        <div className="relative mx-auto aspect-[4/5] w-full max-w-[460px] max-h-[520px] self-center overflow-hidden">
          <Image
            src="/images/Contact%20Section.webp"
            alt="Contact MTNS Academy"
            fill
            priority
            sizes="(max-width: 1024px) 100vw, 460px"
            // className="object-contain object-center p-0"
            className="object-contain object-center p-0 mix-blend-multiply drop-shadow-[0_18px_30px_rgba(0,0,0,0.22)]"
          />
        </div>
      </div>
    </section>
  );
}