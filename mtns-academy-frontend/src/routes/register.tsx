
import { createFileRoute, redirect, Link, useRouter } from '@tanstack/react-router';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useEffect, useState } from 'react';
import { toast } from 'sonner';

import { api, extractApiErrors, getApiErrorMessage } from '@/lib/api';
import type { ApiResponse, User } from '@/types/api';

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

export const Route = createFileRoute('/register')({
  validateSearch: (search: Record<string, unknown>) => ({
    redirect:
      typeof search.redirect === 'string'
        ? search.redirect
        : undefined,
  }),

  beforeLoad: ({ context, search }) => {
    if (context.auth.isAuthenticated) {
      const destination = search.redirect;

      if (
        destination &&
        destination.startsWith('/') &&
        !destination.startsWith('//')
      ) {
        window.location.assign(destination);
        return;
      }

      throw redirect({ to: '/profile' });
    }
  },

  component: RegisterPage,
});

const schema = z
  .object({
    first_name: z.string().min(1, 'First name is required'),
    last_name: z.string().min(1, 'Last name is required'),
    username: z.string().min(1, 'Username is required'),
    email: z.string().min(1, 'Email is required').email('Invalid email address'),
    phone_number: z
      .string()
      .min(1, 'Phone number is required')
      .regex(/^\+[1-9]\d{1,14}$/, 'Use E.164 format, e.g. +1234567890'),
    password: z
      .string()
      .min(8, 'At least 8 characters')
      .regex(/[A-Z]/, 'Must include an uppercase letter')
      .regex(/[^a-zA-Z0-9]/, 'Must include a special character'),
    password2: z.string().min(1, 'Please confirm your password'),
    whatsapp_opt_in: z.boolean().optional(),
  })
  .refine(d => d.password === d.password2, {
    message: 'Passwords do not match',
    path: ['password2'],
  });

type FormData = z.infer<typeof schema>;

function RegisterPage() {
  const router = useRouter();
  const { redirect: redirectTo } = Route.useSearch();

  const [rootError, setRootError] = useState('');

  const {
    register,
    handleSubmit,
    setError,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { whatsapp_opt_in: false },
  });

  useEffect(() => {
    const match = window.location.hash.match(/(?:^#|&)guest-email=([^&]*)/);

    if (!match) return;

    try {
      const guestEmail = decodeURIComponent(match[1]);

      if (guestEmail) {
        setValue('email', guestEmail, { shouldValidate: true });
      }
    } catch {
      // Ignore an invalid fragment; user can enter the email manually.
    }

    window.history.replaceState(
      null,
      '',
      `${window.location.pathname}${window.location.search}`,
    );
  }, [setValue]);

  async function onSubmit(values: FormData) {
    setRootError('');

    try {
      await api.post<ApiResponse<User>>('/users/register', values);

      toast.success('Account created. Verify your account to continue.');

      await router.navigate({
        to: '/login',
        search: {
          verify: 'account',
          email: values.email,
          redirect: redirectTo,
          access: undefined,
        },
      });
    } catch (err) {
      const fieldErrors = extractApiErrors(err);

      const fields = [
        'email',
        'username',
        'phone_number',
        'password',
        'password2',
        'first_name',
        'last_name',
      ] as const;

      let hadFieldError = false;

      for (const f of fields) {
        if (fieldErrors[f]) {
          setError(f, { message: fieldErrors[f] });
          hadFieldError = true;
        }
      }

      if (!hadFieldError) {
        setRootError(
          fieldErrors.root ?? getApiErrorMessage(err),
        );
      }
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4 py-12">
      <div className="w-full max-w-lg space-y-6">
        <div className="text-center space-y-1">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">
            Mtns Academy
          </h1>
          <p className="text-sm text-muted-foreground">
            Create your account
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-xl">Get started</CardTitle>
            <CardDescription>
              Fill in your details to create an account
            </CardDescription>
          </CardHeader>

          <form onSubmit={handleSubmit(onSubmit)} noValidate>
            <CardContent className="space-y-4">
              {rootError && (
                <Alert variant="destructive">
                  <AlertDescription>{rootError}</AlertDescription>
                </Alert>
              )}

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="first_name">First name</Label>
                  <Input
                    id="first_name"
                    placeholder="John"
                    autoComplete="given-name"
                    aria-invalid={!!errors.first_name}
                    {...register('first_name')}
                  />
                  {errors.first_name && (
                    <p className="text-sm text-destructive">
                      {errors.first_name.message}
                    </p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="last_name">Last name</Label>
                  <Input
                    id="last_name"
                    placeholder="Doe"
                    autoComplete="family-name"
                    aria-invalid={!!errors.last_name}
                    {...register('last_name')}
                  />
                  {errors.last_name && (
                    <p className="text-sm text-destructive">
                      {errors.last_name.message}
                    </p>
                  )}
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="username">Username</Label>
                <Input
                  id="username"
                  placeholder="johndoe"
                  autoComplete="username"
                  aria-invalid={!!errors.username}
                  {...register('username')}
                />
                {errors.username && (
                  <p className="text-sm text-destructive">
                    {errors.username.message}
                  </p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="you@example.com"
                  autoComplete="email"
                  aria-invalid={!!errors.email}
                  {...register('email')}
                />
                {errors.email && (
                  <p className="text-sm text-destructive">
                    {errors.email.message}
                  </p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="phone_number">Phone number</Label>
                <Input
                  id="phone_number"
                  type="tel"
                  placeholder="+1234567890"
                  autoComplete="tel"
                  aria-invalid={!!errors.phone_number}
                  {...register('phone_number')}
                />
                {errors.phone_number ? (
                  <p className="text-sm text-destructive">
                    {errors.phone_number.message}
                  </p>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    E.164 format required, e.g. +12125551234
                  </p>
                )}
              </div>

              <div className="rounded-lg border border-border p-4 space-y-2">
                <label className="flex items-start gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    className="mt-1 h-4 w-4 rounded border-input"
                    {...register('whatsapp_opt_in')}
                  />
                  <span className="text-sm">
                    <span className="font-medium">I agree to receive WhatsApp messages (optional).</span>
                    <span className="block text-muted-foreground mt-1">
                      MTNS Academy may contact me on this number about my account,
                      applications, service updates and verification when WhatsApp
                      messaging becomes available. I can withdraw this consent from
                      my profile at any time.
                    </span>
                  </span>
                </label>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="password">Password</Label>
                <Input
                  id="password"
                  type="password"
                  placeholder="â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢"
                  autoComplete="new-password"
                  aria-invalid={!!errors.password}
                  {...register('password')}
                />
                {errors.password ? (
                  <p className="text-sm text-destructive">
                    {errors.password.message}
                  </p>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    Min 8 chars, uppercase + special character
                  </p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="password2">Confirm password</Label>
                <Input
                  id="password2"
                  type="password"
                  placeholder="â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢"
                  autoComplete="new-password"
                  aria-invalid={!!errors.password2}
                  {...register('password2')}
                />
                {errors.password2 && (
                  <p className="text-sm text-destructive">
                    {errors.password2.message}
                  </p>
                )}
              </div>
            </CardContent>

            <CardFooter className="flex-col gap-3">
              <Button
                type="submit"
                className="w-full"
                disabled={isSubmitting}
              >
                {isSubmitting ? 'Creating accountâ€¦' : 'Create account'}
              </Button>

              <p className="text-sm text-muted-foreground">
                Already have an account?{' '}
                <Link
                  to="/login"
                  search={{ redirect: redirectTo, verify: undefined, email: undefined, access: undefined }}
                  className="text-primary font-medium hover:underline"
                >
                  Sign in
                </Link>
              </p>
            </CardFooter>
          </form>
        </Card>
      </div>
    </div>
  );
}


