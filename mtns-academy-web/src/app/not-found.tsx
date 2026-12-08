import { Button, Container } from '@/components/ui';

export default function NotFound() {
  return (
    <Container className="py-24 text-center">
      <p className="text-sm font-medium uppercase tracking-widest text-muted-foreground">404</p>
      <h1 className="mt-3 break-words text-2xl font-semibold tracking-tight sm:text-3xl">We could not find that page</h1>
      <p className="mx-auto mt-3 max-w-md text-muted-foreground">
        The link may be out of date, or the course or article may no longer be published.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Button href="/courses">Browse courses</Button>
        <Button href="/" variant="outline">
          Go home
        </Button>
      </div>
    </Container>
  );
}

