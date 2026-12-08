'use client';

import { useEffect } from 'react';

import { Button, Container } from '@/components/ui';

/** Client component by necessity — an error boundary has to run in the browser.
 *  It is the only one in the app. */
export default function Error({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <Container className="py-24 text-center">
      <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Something went wrong</h1>
      <p className="mx-auto mt-3 max-w-md text-muted-foreground">
        This one is on us. Try again in a moment.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <button
          onClick={reset}
          className="inline-flex items-center justify-center rounded-[--radius-DEFAULT] bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground hover:opacity-90"
        >
          Try again
        </button>
        <Button href="/" variant="outline">
          Go home
        </Button>
      </div>
    </Container>
  );
}

