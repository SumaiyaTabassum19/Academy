import { useState } from 'react';
import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { RiComputerLine, RiSmartphoneLine } from '@remixicon/react';
import { toast } from 'sonner';

import { getApiErrorMessage } from '@/lib/api';
import {
  mySessionsQueryOptions,
  useRevokeOtherSessionsMutation,
  useRevokeSessionMutation,
} from '@/lib/queries';
import type { UserSession } from '@/types/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';

export const Route = createFileRoute('/_authenticated/sessions')({
  loader: ({ context }) => context.queryClient.ensureQueryData(mySessionsQueryOptions),
  component: SessionsPage,
});

function relativeTime(iso: string | null) {
  if (!iso) return 'unknown';
  const seconds = Math.round((Date.now() - new Date(iso).getTime()) / 1000);
  if (seconds < 60) return 'just now';
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} minute${minutes === 1 ? '' : 's'} ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} hour${hours === 1 ? '' : 's'} ago`;
  const days = Math.round(hours / 24);
  return `${days} day${days === 1 ? '' : 's'} ago`;
}

function isMobile(session: UserSession) {
  return /android|iphone|ipad|mobile/i.test(session.user_agent ?? '');
}

function SessionsPage() {
  const { data, isLoading, isError, error } = useQuery(mySessionsQueryOptions);
  const revokeOne = useRevokeSessionMutation();
  const revokeOthers = useRevokeOtherSessionsMutation();
  const [pendingRevoke, setPendingRevoke] = useState<UserSession | null>(null);

  const sessions = data?.items ?? [];
  const others = sessions.filter(s => !s.is_current);

  async function confirmRevoke() {
    if (!pendingRevoke) return;
    try {
      await revokeOne.mutateAsync(pendingRevoke.uuid);
      toast.success(`Signed out of ${pendingRevoke.device_label ?? 'that device'}`);
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    } finally {
      setPendingRevoke(null);
    }
  }

  async function signOutOthers() {
    try {
      const result = await revokeOthers.mutateAsync();
      toast.success(
        result.revoked_count === 0
          ? 'No other devices were signed in'
          : `Signed out of ${result.revoked_count} other device${result.revoked_count === 1 ? '' : 's'}`,
      );
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    }
  }

  if (isLoading) {
    return <div className="p-6 text-muted-foreground animate-pulse">Loading devices…</div>;
  }

  if (isError) {
    return (
      <div className="p-6">
        <Card className="max-w-md text-center">
          <CardHeader>
            <CardTitle className="text-destructive">Failed to load devices</CardTitle>
            <CardDescription>{getApiErrorMessage(error)}</CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 max-w-3xl">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Devices</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Everywhere you are currently signed in. Sign out of anything you do not recognise.
          </p>
        </div>
        <Button variant="outline" onClick={signOutOthers} disabled={others.length === 0 || revokeOthers.isPending}>
          Sign out everywhere else
        </Button>
      </div>

      <div className="space-y-3">
        {sessions.map(session => {
          const Icon = isMobile(session) ? RiSmartphoneLine : RiComputerLine;
          return (
            <Card key={session.uuid} className={session.is_current ? 'ring-1 ring-primary bg-primary/5' : undefined}>
              <CardContent className="flex items-center gap-4 py-4">
                <Icon className="h-6 w-6 shrink-0 text-muted-foreground" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-medium truncate">{session.device_label ?? 'Unknown device'}</span>
                    {session.is_current && <Badge>This device</Badge>}
                  </div>
                  <p className="text-sm text-muted-foreground truncate" title={session.user_agent ?? undefined}>
                    {session.ip_address ?? 'unknown IP'} · active {relativeTime(session.last_active_at)}
                  </p>
                </div>
                {/* Revoking your own session would 401 the very next request, so
                    the current device is signed out through the sidebar instead. */}
                <Button
                  variant="destructive"
                  size="sm"
                  disabled={session.is_current || revokeOne.isPending}
                  title={session.is_current ? 'Use Sign out to end this session' : undefined}
                  onClick={() => setPendingRevoke(session)}
                >
                  Revoke
                </Button>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Dialog open={pendingRevoke !== null} onOpenChange={open => !open && setPendingRevoke(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Sign out this device?</DialogTitle>
            <DialogDescription>
              {pendingRevoke?.device_label ?? 'That device'} will be signed out immediately and will need to
              sign in again.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setPendingRevoke(null)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={confirmRevoke} disabled={revokeOne.isPending}>
              Sign out device
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
