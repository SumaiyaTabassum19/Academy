import { useState } from 'react';
import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';

import { getApiErrorMessage } from '@/lib/api';
import {
  useDeleteUserMutation,
  useRestoreUserMutation,
  useUpdateUserStatusMutation,
  usersQueryOptions,
} from '@/lib/queries';
import type { User, UserStatus } from '@/types/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

export const Route = createFileRoute('/_authenticated/users/')({
  loader: ({ context }) => context.queryClient.ensureQueryData(usersQueryOptions()),
  component: UsersPage,
});

const STATUS_VARIANT: Record<UserStatus, 'default' | 'secondary' | 'destructive' | 'outline'> = {
  active: 'default',
  pending_verification: 'secondary',
  suspended: 'destructive',
  inactive: 'outline',
};

const STATUS_LABEL: Record<UserStatus, string> = {
  active: 'Active',
  pending_verification: 'Pending',
  suspended: 'Suspended',
  inactive: 'Inactive',
};

function fullName(user: User) {
  const name = [user.first_name, user.last_name].filter(Boolean).join(' ');
  return name || user.username;
}

function UsersPage() {
  const { data, isLoading, isError, error } = useQuery(usersQueryOptions());
  const updateStatus = useUpdateUserStatusMutation();
  const deleteUser = useDeleteUserMutation();
  const restoreUser = useRestoreUserMutation();

  const [search, setSearch] = useState('');
  const [pendingDelete, setPendingDelete] = useState<User | null>(null);

  const users = (data?.items ?? []).filter(u => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return [u.email, u.username, u.first_name, u.last_name]
      .filter(Boolean)
      .some(v => String(v).toLowerCase().includes(q));
  });

  async function changeStatus(user: User, status: UserStatus) {
    try {
      await updateStatus.mutateAsync({ uuid: user.uuid, status });
      toast.success(`${fullName(user)} is now ${STATUS_LABEL[status].toLowerCase()}`);
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    }
  }

  async function confirmDelete() {
    if (!pendingDelete) return;
    try {
      await deleteUser.mutateAsync(pendingDelete.uuid);
      toast.success(`${fullName(pendingDelete)} deactivated`);
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    } finally {
      setPendingDelete(null);
    }
  }

  async function restore(user: User) {
    try {
      await restoreUser.mutateAsync(user.uuid);
      toast.success(`${fullName(user)} restored`);
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    }
  }

  if (isLoading) {
    return <div className="p-6 text-muted-foreground animate-pulse">Loading users…</div>;
  }

  if (isError) {
    return (
      <div className="p-6">
        <Card className="max-w-md text-center">
          <CardHeader>
            <CardTitle className="text-destructive">Failed to load users</CardTitle>
            <CardDescription>{getApiErrorMessage(error)}</CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Users</h1>
        <p className="text-sm text-muted-foreground mt-1">
          {data?.total ?? 0} account{data?.total === 1 ? '' : 's'}. Deactivating is reversible; permanent
          deletion is superadmin-only and not offered here.
        </p>
      </div>

      <Input
        placeholder="Search by name, username or email…"
        value={search}
        onChange={e => setSearch(e.target.value)}
        className="max-w-sm"
      />

      <div className="space-y-2">
        {users.map(user => (
          <Card key={user.uuid}>
            <CardContent className="flex flex-wrap items-center gap-4 py-4">
              <div className="flex-1 min-w-48">
                <div className="flex items-center gap-2">
                  <span className="font-medium">{fullName(user)}</span>
                  <Badge variant={STATUS_VARIANT[user.status]}>{STATUS_LABEL[user.status]}</Badge>
                </div>
                <p className="text-sm text-muted-foreground truncate">
                  {user.email} · @{user.username}
                </p>
              </div>

              <Select value={user.status} onValueChange={v => changeStatus(user, v as UserStatus)}>
                <SelectTrigger className="w-40">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {(Object.keys(STATUS_LABEL) as UserStatus[]).map(s => (
                    <SelectItem key={s} value={s}>
                      {STATUS_LABEL[s]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>

              {user.deleted_at ? (
                <Button variant="outline" size="sm" onClick={() => restore(user)}>
                  Restore
                </Button>
              ) : (
                <Button variant="destructive" size="sm" onClick={() => setPendingDelete(user)}>
                  Deactivate
                </Button>
              )}
            </CardContent>
          </Card>
        ))}

        {users.length === 0 && (
          <p className="text-sm text-muted-foreground py-8 text-center">No users match that search.</p>
        )}
      </div>

      <Dialog open={pendingDelete !== null} onOpenChange={open => !open && setPendingDelete(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Deactivate this account?</DialogTitle>
            <DialogDescription>
              {pendingDelete ? fullName(pendingDelete) : 'This user'} will be set to inactive and will not be
              able to sign in. This can be undone with Restore.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setPendingDelete(null)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={confirmDelete} disabled={deleteUser.isPending}>
              Deactivate
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
