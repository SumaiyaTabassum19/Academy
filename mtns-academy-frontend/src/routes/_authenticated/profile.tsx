import { createFileRoute, Link } from '@tanstack/react-router';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';

import { getApiErrorMessage } from '@/lib/api';
import { profileQueryOptions, useSetTwoFactorMutation, useUpdateProfileMutation } from '@/lib/queries';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';

export const Route = createFileRoute('/_authenticated/profile')({
  loader: ({ context }) => context.queryClient.ensureQueryData(profileQueryOptions),
  component: ProfilePage,
});


const statusConfig = {
  active: { label: 'Active', variant: 'default' as const },
  pending_verification: { label: 'Pending Verification', variant: 'secondary' as const },
  suspended: { label: 'Suspended', variant: 'destructive' as const },
  inactive: { label: 'Inactive', variant: 'outline' as const },
};

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

function ProfilePage() {
  const { data: user, isLoading, isError, error } = useQuery(profileQueryOptions);


  const setTwoFactor = useSetTwoFactorMutation();
  const updateProfile = useUpdateProfileMutation();

  const [isEditingProfile, setIsEditingProfile] = useState(false);
  const [profileValues, setProfileValues] = useState({
    first_name: '',
    last_name: '',
    phone_number: '',
  });
  async function toggleTwoFactor(enabled: boolean) {
    try {
      const result = await setTwoFactor.mutateAsync(enabled);
      toast.success(
        result.two_factor_enabled
          ? 'Two-factor enabled. You will be emailed a code at each sign-in.'
          : 'Two-factor disabled.',
      );
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    }
  }

  if (isLoading) {
    return (
      <div className="p-6 text-muted-foreground animate-pulse">Loading profile…</div>
    );
  }

  if (isError || !user) {
    return (
      <div className="p-6">
        <Card className="max-w-md text-center">
          <CardHeader>
            <CardTitle className="text-destructive">Failed to load profile</CardTitle>
            <CardDescription>{getApiErrorMessage(error)}</CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  function startEditingProfile() {
    if (!user) return;

    setProfileValues({
      first_name: user.first_name ?? '',
      last_name: user.last_name ?? '',
      phone_number: user.phone_number ?? '',
    });
    setIsEditingProfile(true);
  }

  function cancelEditingProfile() {
    setIsEditingProfile(false);
  }

  async function saveProfile() {
    if (!user) return;

    const phone = profileValues.phone_number.trim();

    if (!/^\+[1-9]\d{1,14}$/.test(phone)) {
      toast.error('Use a valid international phone number, e.g. +8801XXXXXXXXX.');
      return;
    }

    try {
      await updateProfile.mutateAsync({
        first_name: profileValues.first_name.trim() || null,
        last_name: profileValues.last_name.trim() || null,
        phone_number: phone,
      });
      setIsEditingProfile(false);
      toast.success('Profile information updated.');
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    }
  }
  const initials = [user.first_name, user.last_name]
    .filter(Boolean)
    .map(n => n![0].toUpperCase())
    .join('') || user.username[0].toUpperCase();

  const status = statusConfig[user.status] ?? { label: user.status, variant: 'outline' as const };
  const fullName = [user.first_name, user.last_name].filter(Boolean).join(' ') || user.username;

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 max-w-4xl mx-auto space-y-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex flex-col sm:flex-row items-center sm:items-start gap-5">
              <Avatar className="h-20 w-20 text-2xl shrink-0">
                <AvatarFallback className="bg-primary/10 text-primary font-semibold">
                  {initials}
                </AvatarFallback>
              </Avatar>
              <div className="text-center sm:text-left space-y-1 min-w-0">
                <h2 className="text-2xl font-bold text-foreground truncate">{fullName}</h2>
                <p className="text-muted-foreground">@{user.username}</p>
                <div className="pt-1">
                  <Badge variant={status.variant}>{status.label}</Badge>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>


        <Card>
          <CardHeader>
            <CardTitle className="text-base">Security</CardTitle>
            <CardDescription>How this account is protected at sign-in.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="font-medium">Two-factor authentication</p>
                <p className="text-sm text-muted-foreground">
                  {user.two_factor_enabled
                    ? 'A code is emailed to you after your password at each sign-in.'
                    : 'Add an emailed code on top of your password.'}
                </p>
              </div>
              <Button
                variant={user.two_factor_enabled ? 'outline' : 'default'}
                size="sm"
                disabled={setTwoFactor.isPending}
                onClick={() => toggleTwoFactor(!user.two_factor_enabled)}
              >
                {user.two_factor_enabled ? 'Turn off' : 'Turn on'}
              </Button>
            </div>

            {user.two_factor_enabled && (
              <p className="text-xs text-muted-foreground">
                With two-factor on, passwordless email sign-in is disabled for this account — it would
                otherwise let anyone with your inbox skip the password entirely.
              </p>
            )}

            <Separator />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="font-medium">Devices</p>
                <p className="text-sm text-muted-foreground">See and sign out of anywhere you are signed in.</p>
              </div>
              <Button variant="outline" size="sm" asChild>
                <Link to="/sessions">Manage devices</Link>
              </Button>
            </div>
          </CardContent>
        </Card>


        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <Card>
  <CardHeader>
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <CardTitle className="text-base">Personal information</CardTitle>
        <CardDescription>
          View and update your personal information.
        </CardDescription>
      </div>

      {!isEditingProfile ? (
        <Button type="button" size="sm" variant="outline" onClick={startEditingProfile}>
          Edit Profile
        </Button>
      ) : (
        <div className="flex gap-2">
          <Button
            type="button"
            size="sm"
            disabled={updateProfile.isPending}
            onClick={() => void saveProfile()}
          >
            {updateProfile.isPending ? 'Saving...' : 'Save Changes'}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={updateProfile.isPending}
            onClick={cancelEditingProfile}
          >
            Cancel
          </Button>
        </div>
      )}
    </div>
  </CardHeader>

  <CardContent className="space-y-5">
    <div className="space-y-2">
      <label htmlFor="profile-first-name" className="text-sm font-medium">First name</label>
      {isEditingProfile ? (
        <input
          id="profile-first-name"
          type="text"
          maxLength={100}
          value={profileValues.first_name}
          onChange={event => setProfileValues(current => ({ ...current, first_name: event.target.value }))}
          className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
        />
      ) : (
        <p className="text-sm text-foreground">{user.first_name || <span className="text-muted-foreground">Not provided</span>}</p>
      )}
    </div>

    <Separator />

    <div className="space-y-2">
      <label htmlFor="profile-last-name" className="text-sm font-medium">Last name</label>
      {isEditingProfile ? (
        <input
          id="profile-last-name"
          type="text"
          maxLength={100}
          value={profileValues.last_name}
          onChange={event => setProfileValues(current => ({ ...current, last_name: event.target.value }))}
          className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
        />
      ) : (
        <p className="text-sm text-foreground">{user.last_name || <span className="text-muted-foreground">Not provided</span>}</p>
      )}
    </div>

    <Separator />

    <div className="space-y-2">
      <label htmlFor="profile-phone-number" className="text-sm font-medium">Phone number</label>
      {isEditingProfile ? (
        <input
          id="profile-phone-number"
          type="tel"
          required
          maxLength={16}
          pattern="\+[1-9][0-9]{1,14}"
          title="Use international format, e.g. +8801XXXXXXXXX"
          placeholder="+8801XXXXXXXXX"
          value={profileValues.phone_number}
          onChange={event => setProfileValues(current => ({ ...current, phone_number: event.target.value }))}
          className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
        />
      ) : (
        <p className="text-sm text-foreground">{user.phone_number || <span className="text-muted-foreground">Not provided</span>}</p>
      )}
    </div>

    <Separator />

    <div className="space-y-1">
      <p className="text-sm font-medium">Email</p>
      <p className="break-all text-sm text-foreground">{user.email}</p>
      <p className="text-xs text-muted-foreground">Email address cannot be changed here.</p>
    </div>
  </CardContent>
</Card>


          <Card>
            <CardHeader>
              <CardTitle className="text-base">Account details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <InfoRow label="Username" value={`@${user.username}`} />
              <Separator />
              <InfoRow label="Status">
                <Badge variant={status.variant} className="text-xs">
                  {status.label}
                </Badge>
              </InfoRow>
              <Separator />
              <InfoRow label="Member since" value={formatDate(user.created_at)} />
              <Separator />
              <InfoRow label="Last updated" value={formatDate(user.updated_at)} />
            </CardContent>
          </Card>
        </div>
    </div>
  );
}


function InfoRow({
  label,
  value,
  children,
}: {
  label: string;
  value?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="flex items-center justify-between gap-4 min-w-0">
      <span className="text-sm text-muted-foreground shrink-0">{label}</span>
      {children ?? (
        <span className="text-sm font-medium text-foreground text-right truncate">{value}</span>
      )}
    </div>
  );
}



