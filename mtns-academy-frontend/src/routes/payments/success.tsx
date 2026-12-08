import { createFileRoute, Link } from '@tanstack/react-router';

export const Route = createFileRoute('/payments/success')({
  component: PaymentSuccessPage,
});

function PaymentSuccessPage() {
  return (
    <main className="min-h-screen flex items-center justify-center p-6">
      <div className="w-full max-w-md rounded-xl border p-5 text-center space-y-4 sm:p-8">
        <div className="text-5xl">✓</div>
        <h1 className="text-2xl font-bold text-foreground">Payment Successful!</h1>
        <p className="text-muted-foreground">
          Your payment has been verified successfully.
        </p>
        <Link to="/my-enrollments" className="inline-block rounded-md bg-primary px-5 py-3 text-primary-foreground">
          View My Enrollments
        </Link>
      </div>
    </main>
  );
}

