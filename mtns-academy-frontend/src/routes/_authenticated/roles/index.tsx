import { createFileRoute, Link } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useState } from 'react';
import { toast } from 'sonner';
import { RiAddLine, RiEditLine, RiKey2Line, RiShieldCheckLine } from '@remixicon/react';

import { rolesQueryOptions, useCreateRoleMutation, useUpdateRoleMutation } from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import type { Role } from '@/types/api';

export const Route = createFileRoute('/_authenticated/roles/')({
  loader: ({ context }) => context.queryClient.ensureQueryData(rolesQueryOptions()),
  component: RolesPage,
});

const schema = z.object({
  name: z.string().min(1, 'Name is required').max(50),
  description: z.string().max(1000).optional(),
});

type FormData = z.infer<typeof schema>;

function RolesPage() {
  const [createOpen, setCreateOpen] = useState(false);
  const [editTarget, setEditTarget] = useState<Role | null>(null);
  const [editError, setEditError] = useState('');

  const { data } = useQuery(rolesQueryOptions());
  const roles = data?.items ?? [];

  const createMutation = useCreateRoleMutation();
  const updateMutation = useUpdateRoleMutation(editTarget?.uuid ?? '');

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const {
    register: registerEdit,
    handleSubmit: handleSubmitEdit,
    reset: resetEdit,
    formState: { errors: editErrors },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function onCreate(values: FormData) {
    try {
      await createMutation.mutateAsync({ name: values.name, description: values.description || undefined });
      toast.success(`Role "${values.name}" created.`);
      reset();
      setCreateOpen(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  function openEdit(role: Role) {
    setEditTarget(role);
    setEditError('');
    resetEdit({ name: role.name, description: role.description ?? '' });
  }

  async function onEdit(values: FormData) {
    if (!editTarget) return;
    setEditError('');
    try {
      await updateMutation.mutateAsync({ name: values.name, description: values.description || '' });
      toast.success('Role updated.');
      setEditTarget(null);
    } catch (err) {
      setEditError(getApiErrorMessage(err));
    }
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <RiShieldCheckLine className="h-5 w-5 text-primary" />
          <h1 className="text-xl font-semibold text-foreground">Roles</h1>
        </div>
        <Button size="sm" onClick={() => setCreateOpen(true)}>
          <RiAddLine className="h-4 w-4 mr-1.5" />
          New Role
        </Button>
      </div>

      <div>
        {roles.length === 0 ? (
          <div className="text-center py-16 space-y-3">
            <RiShieldCheckLine className="h-12 w-12 text-muted-foreground/40 mx-auto" />
            <p className="text-muted-foreground">No roles yet.</p>
            <Button variant="outline" onClick={() => setCreateOpen(true)}>
              Create your first role
            </Button>
          </div>
        ) : (
          <div className="rounded-md border border-border overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50 border-b border-border">
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Name</th>
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Description</th>
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Permissions</th>
                  <th className="h-10 px-4 text-right font-medium text-muted-foreground">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {roles.map(role => (
                  <tr key={role.uuid} className="hover:bg-muted/30 transition-colors">
                    <td className="px-4 py-3 font-medium whitespace-nowrap text-foreground">{role.name}</td>
                    <td className="px-4 py-3 text-muted-foreground max-w-md truncate">
                      {role.description ?? <span className="text-muted-foreground/50">—</span>}
                    </td>
                    <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                      {role.permissions.length}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1">
                        <Button variant="ghost" size="sm" className="h-8" asChild>
                          <Link to="/roles/$uuid" params={{ uuid: role.uuid }}>
                            <RiKey2Line className="h-4 w-4 mr-1.5" />
                            Manage permissions
                          </Link>
                        </Button>
                        <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => openEdit(role)}>
                          <RiEditLine className="h-4 w-4" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Dialog open={createOpen} onOpenChange={open => { setCreateOpen(open); if (!open) reset(); }}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>New role</DialogTitle>
            <DialogDescription>Create a role to group permissions and assign to users.</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmit(onCreate)} noValidate className="space-y-4 pt-2">
            <div className="space-y-1.5">
              <Label htmlFor="new-name">Name</Label>
              <Input
                id="new-name"
                placeholder="e.g. Instructor"
                aria-invalid={!!errors.name}
                {...register('name')}
              />
              {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="new-desc">Description (optional)</Label>
              <Textarea id="new-desc" rows={3} placeholder="Brief description…" {...register('description')} />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => { setCreateOpen(false); reset(); }}>
                Cancel
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting ? 'Creating…' : 'Create'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog open={!!editTarget} onOpenChange={open => !open && setEditTarget(null)}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Edit role</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleSubmitEdit(onEdit)} noValidate className="space-y-4 pt-2">
            {editError && <p className="text-sm text-destructive">{editError}</p>}
            <div className="space-y-1.5">
              <Label htmlFor="edit-name">Name</Label>
              <Input id="edit-name" aria-invalid={!!editErrors.name} {...registerEdit('name')} />
              {editErrors.name && <p className="text-sm text-destructive">{editErrors.name.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="edit-desc">Description</Label>
              <Textarea id="edit-desc" rows={3} {...registerEdit('description')} />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setEditTarget(null)}>
                Cancel
              </Button>
              <Button type="submit" disabled={updateMutation.isPending}>
                {updateMutation.isPending ? 'Saving…' : 'Save'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}

