import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useState } from 'react';
import { toast } from 'sonner';
import { RiAddLine, RiDeleteBinLine, RiEditLine, RiPriceTag3Line } from '@remixicon/react';

import {
  courseCategoriesQueryOptions,
  useCreateCategoryMutation,
  useDeleteCategoryMutation,
  useUpdateCategoryMutation,
} from '@/lib/queries';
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
import type { CourseCategory } from '@/types/api';

export const Route = createFileRoute('/_authenticated/course-categories/')({
  loader: ({ context }) => context.queryClient.ensureQueryData(courseCategoriesQueryOptions()),
  component: CourseCategoriesPage,
});

const schema = z.object({
  name: z.string().min(1, 'Name is required').max(200),
  description: z.string().max(1000).optional(),
});

type FormData = z.infer<typeof schema>;

function CourseCategoriesPage() {
  const [createOpen, setCreateOpen] = useState(false);
  const [editTarget, setEditTarget] = useState<CourseCategory | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<CourseCategory | null>(null);
  const [editError, setEditError] = useState('');

  const { data } = useQuery(courseCategoriesQueryOptions());
  const categories = data?.items ?? [];

  const createMutation = useCreateCategoryMutation();
  const updateMutation = useUpdateCategoryMutation();
  const deleteMutation = useDeleteCategoryMutation();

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
      toast.success(`Category "${values.name}" created.`);
      reset();
      setCreateOpen(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  function openEdit(cat: CourseCategory) {
    setEditTarget(cat);
    setEditError('');
    resetEdit({ name: cat.name, description: cat.description ?? '' });
  }

  async function onEdit(values: FormData) {
    if (!editTarget) return;
    setEditError('');
    try {
      await updateMutation.mutateAsync({
        uuid: editTarget.uuid,
        data: { name: values.name, description: values.description || '' },
      });
      toast.success('Category updated.');
      setEditTarget(null);
    } catch (err) {
      setEditError(getApiErrorMessage(err));
    }
  }

  async function onDelete() {
    if (!deleteTarget) return;
    try {
      await deleteMutation.mutateAsync(deleteTarget.uuid);
      toast.success(`Category "${deleteTarget.name}" deleted.`);
      setDeleteTarget(null);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <RiPriceTag3Line className="h-5 w-5 text-primary" />
          <h1 className="text-xl font-semibold text-foreground">Course Categories</h1>
        </div>
        <Button size="sm" onClick={() => setCreateOpen(true)}>
          <RiAddLine className="h-4 w-4 mr-1.5" />
          New Category
        </Button>
      </div>

      <div>
        {categories.length === 0 ? (
          <div className="text-center py-16 space-y-3">
            <RiPriceTag3Line className="h-12 w-12 text-muted-foreground/40 mx-auto" />
            <p className="text-muted-foreground">No categories yet.</p>
            <Button variant="outline" onClick={() => setCreateOpen(true)}>
              Create your first category
            </Button>
          </div>
        ) : (
          <div className="rounded-md border border-border overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50 border-b border-border">
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Name</th>
                  <th className="h-10 px-4 text-left font-medium text-muted-foreground">Description</th>
                  <th className="h-10 px-4 text-right font-medium text-muted-foreground">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {categories.map(cat => (
                  <tr key={cat.uuid} className="hover:bg-muted/30 transition-colors">
                    <td className="px-4 py-3 font-medium text-foreground whitespace-nowrap">{cat.name}</td>
                    <td className="px-4 py-3 text-muted-foreground max-w-md truncate">
                      {cat.description ?? <span className="text-muted-foreground/50">—</span>}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1">
                        <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => openEdit(cat)}>
                          <RiEditLine className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8 text-destructive hover:text-destructive"
                          onClick={() => setDeleteTarget(cat)}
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
      </div>

      <Dialog open={createOpen} onOpenChange={open => { setCreateOpen(open); if (!open) reset(); }}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>New category</DialogTitle>
            <DialogDescription>Create a category to organise your courses.</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmit(onCreate)} noValidate className="space-y-4 pt-2">
            <div className="space-y-1.5">
              <Label htmlFor="new-name">Name</Label>
              <Input
                id="new-name"
                placeholder="e.g. Web Development"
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
            <DialogTitle>Edit category</DialogTitle>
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

      <Dialog open={!!deleteTarget} onOpenChange={open => !open && setDeleteTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete category?</DialogTitle>
            <DialogDescription>
              Deleting <strong>{deleteTarget?.name}</strong> will fail if courses are still using it.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteTarget(null)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={onDelete} disabled={deleteMutation.isPending}>
              {deleteMutation.isPending ? 'Deleting…' : 'Delete'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

