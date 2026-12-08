import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useState } from 'react';
import { toast } from 'sonner';
import { RiAddLine, RiKey2Line } from '@remixicon/react';

import { permissionsQueryOptions, useCreatePermissionMutation } from '@/lib/queries';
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

export const Route = createFileRoute('/_authenticated/permissions/')({
  loader: ({ context }) => context.queryClient.ensureQueryData(permissionsQueryOptions()),
  component: PermissionsPage,
});

const schema = z.object({
  name: z.string().min(1, 'Name is required').max(100),
  resource: z.string().min(1, 'Resource is required').max(50),
  action: z.string().min(1, 'Action is required').max(50),
  description: z.string().max(1000).optional(),
});

type FormData = z.infer<typeof schema>;

function PermissionsPage() {
  const [createOpen, setCreateOpen] = useState(false);

  const { data } = useQuery(permissionsQueryOptions());
  const permissions = data?.items ?? [];

  const createMutation = useCreatePermissionMutation();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function onCreate(values: FormData) {
    try {
      await createMutation.mutateAsync({
        name: values.name,
        resource: values.resource,
        action: values.action,
        description: values.description || undefined,
      });
      toast.success(`Permission "${values.name}" created.`);
      reset();
      setCreateOpen(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <RiKey2Line className="h-5 w-5 text-primary" />
          <h1 className="text-xl font-semibold text-foreground">Permissions</h1>
        </div>
        <Button size="sm" onClick={() => setCreateOpen(true)}>
          <RiAddLine className="h-4 w-4 mr-1.5" />
          New Permission
        </Button>
      </div>

      <div>
        {permissions.length === 0 ? (
          <div className="text-center py-16 space-y-3">
            <RiKey2Line className="h-12 w-12 text-muted-foreground/40 mx-auto" />
            <p className="text-muted-foreground">No permissions yet.</p>
            <Button variant="outline" onClick={() => setCreateOpen(true)}>
              Create your first permission
            </Button>
          </div>
        ) : (
          <div className="rounded-md border border-border overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50 border-b border-border">
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Name</th>
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Resource</th>
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Action</th>
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {permissions.map(perm => (
                  <tr key={perm.uuid} className="hover:bg-muted/30 transition-colors">
                    <td className="px-4 py-3 font-medium text-foreground whitespace-nowrap">{perm.name}</td>
                    <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">{perm.resource}</td>
                    <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">{perm.action}</td>
                    <td className="px-4 py-3 text-muted-foreground max-w-md truncate">
                      {perm.description ?? <span className="text-muted-foreground/50">—</span>}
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
            <DialogTitle>New permission</DialogTitle>
            <DialogDescription>Create a permission to attach to roles.</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmit(onCreate)} noValidate className="space-y-4 pt-2">
            <div className="space-y-1.5">
              <Label htmlFor="new-name">Name</Label>
              <Input
                id="new-name"
                placeholder="e.g. courses:create"
                aria-invalid={!!errors.name}
                {...register('name')}
              />
              {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="new-resource">Resource</Label>
                <Input
                  id="new-resource"
                  placeholder="e.g. courses"
                  aria-invalid={!!errors.resource}
                  {...register('resource')}
                />
                {errors.resource && (
                  <p className="text-sm text-destructive">{errors.resource.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="new-action">Action</Label>
                <Input
                  id="new-action"
                  placeholder="e.g. create"
                  aria-invalid={!!errors.action}
                  {...register('action')}
                />
                {errors.action && <p className="text-sm text-destructive">{errors.action.message}</p>}
              </div>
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
    </div>
  );
}


