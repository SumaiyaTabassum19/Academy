import { createFileRoute, Link } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { toast } from 'sonner';
import { RiArrowLeftLine, RiDeleteBinLine, RiShieldCheckLine, RiUserLine } from '@remixicon/react';

import {
  permissionsQueryOptions,
  roleQueryOptions,
  rolePermissionsQueryOptions,
  useAssignPermissionToRoleMutation,
  useAssignRoleToUserMutation,
  useRevokePermissionFromRoleMutation,
  useRevokeRoleFromUserMutation,
  usersForPickerQueryOptions,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

export const Route = createFileRoute('/_authenticated/roles/$uuid')({
  loader: ({ context, params }) =>
    context.queryClient.ensureQueryData(roleQueryOptions(params.uuid)),
  component: RoleDetailPage,
});

function RoleDetailPage() {
  const { uuid } = Route.useParams();
  const { data: role, isLoading } = useQuery(roleQueryOptions(uuid));
  const { data: rolePermissions } = useQuery(rolePermissionsQueryOptions(uuid));
  const { data: allPermissionsData } = useQuery(permissionsQueryOptions());
  const { data: usersData } = useQuery(usersForPickerQueryOptions());

  const [selectedPermissionUuids, setSelectedPermissionUuids] = useState<Set<string>>(new Set());
  const [selectedUserUuid, setSelectedUserUuid] = useState('');

  const assignPermission = useAssignPermissionToRoleMutation(uuid);
  const revokePermission = useRevokePermissionFromRoleMutation(uuid);
  const assignRoleToUser = useAssignRoleToUserMutation(uuid);
  const revokeRoleFromUser = useRevokeRoleFromUserMutation(uuid);

  if (isLoading || !role) {
    return <div className="p-6 text-muted-foreground animate-pulse">Loading…</div>;
  }

  const assignedPermissions = rolePermissions?.permissions ?? [];
  const assignedUuids = new Set(assignedPermissions.map(p => p.permission.uuid));
  const availablePermissions = (allPermissionsData?.items ?? []).filter(
    p => !assignedUuids.has(p.uuid),
  );
  const users = usersData?.items ?? [];

  function togglePermissionSelection(permissionUuid: string, checked: boolean) {
    setSelectedPermissionUuids(prev => {
      const next = new Set(prev);
      if (checked) next.add(permissionUuid);
      else next.delete(permissionUuid);
      return next;
    });
  }

  function toggleSelectAllPermissions(checked: boolean) {
    setSelectedPermissionUuids(checked ? new Set(availablePermissions.map(p => p.uuid)) : new Set());
  }

  async function onAssignSelectedPermissions() {
    const uuids = Array.from(selectedPermissionUuids);
    if (uuids.length === 0) return;

    const results = await Promise.allSettled(uuids.map(id => assignPermission.mutateAsync(id)));
    const failed = results.filter(r => r.status === 'rejected').length;
    const succeeded = uuids.length - failed;

    if (succeeded > 0) {
      toast.success(`${succeeded} permission${succeeded === 1 ? '' : 's'} assigned.`);
    }
    if (failed > 0) {
      toast.error(`${failed} permission${failed === 1 ? '' : 's'} failed to assign.`);
    }
    setSelectedPermissionUuids(new Set());
  }

  async function onRevokePermission(permissionUuid: string) {
    try {
      await revokePermission.mutateAsync(permissionUuid);
      toast.success('Permission revoked.');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function onAssignRoleToUser() {
    if (!selectedUserUuid) return;
    try {
      await assignRoleToUser.mutateAsync(selectedUserUuid);
      toast.success('Role assigned to user.');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function onRevokeRoleFromUser() {
    if (!selectedUserUuid) return;
    try {
      await revokeRoleFromUser.mutateAsync(selectedUserUuid);
      toast.success('Role revoked from user.');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 max-w-4xl mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" className="h-9 w-9 shrink-0" asChild>
          <Link to="/roles">
            <RiArrowLeftLine className="h-5 w-5" />
          </Link>
        </Button>
        <div className="flex-1 min-w-0">
          <h1 className="text-2xl font-semibold text-foreground truncate">{role.name}</h1>
          {role.description && (
            <p className="text-sm text-muted-foreground mt-0.5">{role.description}</p>
          )}
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <RiShieldCheckLine className="h-4 w-4" />
            Permissions
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {assignedPermissions.length === 0 ? (
            <p className="text-sm text-muted-foreground">No permissions assigned to this role yet.</p>
          ) : (
            <div className="rounded-md border border-border overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-muted/50 border-b border-border">
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Name</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Resource</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Action</th>
                    <th className="h-10 px-4 text-right font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {assignedPermissions.map(({ permission }) => (
                    <tr key={permission.uuid} className="hover:bg-muted/30 transition-colors">
                      <td className="px-4 py-3 font-medium text-foreground whitespace-nowrap">
                        {permission.name}
                      </td>
                      <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                        {permission.resource}
                      </td>
                      <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                        {permission.action}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end">
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-destructive hover:text-destructive"
                            disabled={revokePermission.isPending}
                            onClick={() => onRevokePermission(permission.uuid)}
                          >
                            <RiDeleteBinLine className="h-4 w-4" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {availablePermissions.length === 0 ? (
            <p className="text-sm text-muted-foreground">All permissions are already assigned to this role.</p>
          ) : (
            <div className="space-y-3">
              <div className="rounded-md border border-border max-h-64 overflow-y-auto divide-y divide-border">
                <label className="flex items-center gap-2.5 px-3 py-2 bg-muted/50 cursor-pointer">
                  <Checkbox
                    checked={
                      selectedPermissionUuids.size > 0 &&
                      selectedPermissionUuids.size === availablePermissions.length
                    }
                    onCheckedChange={checked => toggleSelectAllPermissions(checked === true)}
                  />
                  <span className="text-sm font-medium text-foreground">
                    Select all ({availablePermissions.length})
                  </span>
                </label>
                {availablePermissions.map(perm => (
                  <label
                    key={perm.uuid}
                    className="flex items-center gap-2.5 px-3 py-2 hover:bg-muted/30 cursor-pointer"
                  >
                    <Checkbox
                      checked={selectedPermissionUuids.has(perm.uuid)}
                      onCheckedChange={checked => togglePermissionSelection(perm.uuid, checked === true)}
                    />
                    <span className="text-sm text-foreground">{perm.name}</span>
                    <span className="text-xs text-muted-foreground ml-auto">
                      {perm.resource}:{perm.action}
                    </span>
                  </label>
                ))}
              </div>
              <Button
                size="sm"
                disabled={selectedPermissionUuids.size === 0 || assignPermission.isPending}
                onClick={onAssignSelectedPermissions}
              >
                {assignPermission.isPending
                  ? 'Assigning…'
                  : `Assign selected${selectedPermissionUuids.size > 0 ? ` (${selectedPermissionUuids.size})` : ''}`}
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <RiUserLine className="h-4 w-4" />
            Users
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm text-muted-foreground">
            Assign or revoke this role for a specific user. There is no listing of every user who
            currently holds this role — pick a user to manage their membership.
          </p>
          <div className="flex items-center gap-2">
            <Select value={selectedUserUuid} onValueChange={setSelectedUserUuid}>
              <SelectTrigger className="w-72">
                <SelectValue placeholder="Select a user…" />
              </SelectTrigger>
              <SelectContent>
                {users.map(user => (
                  <SelectItem key={user.uuid} value={user.uuid}>
                    {user.username} ({user.email})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button
              size="sm"
              variant="outline"
              disabled={!selectedUserUuid || assignRoleToUser.isPending}
              onClick={onAssignRoleToUser}
            >
              Assign role to user
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="text-destructive hover:text-destructive"
              disabled={!selectedUserUuid || revokeRoleFromUser.isPending}
              onClick={onRevokeRoleFromUser}
            >
              Revoke role from user
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

