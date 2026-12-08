import { createFileRoute } from '@tanstack/react-router';
import { useState } from 'react';
import type { FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  adminCounselingPackagesQueryOptions,
  useArchiveCounselingPackageMutation,
  useCreateCounselingPackageMutation,
  useUpdateCounselingPackageMutation,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Label } from '@/components/ui/label';

export const Route = createFileRoute('/_authenticated/counseling/packages')({
  component: CounselingPackagesPage,
});

function CounselingPackagesPage() {
  const packages = useQuery(adminCounselingPackagesQueryOptions());
  const createPackage = useCreateCounselingPackageMutation();
  const updatePackage = useUpdateCounselingPackageMutation();
  const archivePackage = useArchiveCounselingPackageMutation();

  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [duration, setDuration] = useState('20');
  const [price, setPrice] = useState('0');
  const [error, setError] = useState('');

  const isSaving = createPackage.isPending || updatePackage.isPending;

  function resetForm() {
    setEditingId(null);
    setName('');
    setDescription('');
    setDuration('20');
    setPrice('0');
    setError('');
  }

  function startEditing(item: NonNullable<typeof packages.data>[number]) {
    setEditingId(item.id);
    setName(item.name);
    setDescription(item.description ?? '');
    setDuration(String(item.duration_minutes));
    setPrice(String(item.price));
    setError('');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');

    const payload = {
      name: name.trim(),
      description: description.trim() || undefined,
      duration_minutes: Number(duration),
      price,
      currency: 'BDT',
    };

    if (!payload.name || payload.duration_minutes < 1 || Number(price) < 0) {
      setError('Please enter a valid package name, duration and fee.');
      return;
    }

    try {
      if (editingId !== null) {
        await updatePackage.mutateAsync({
          id: editingId,
          data: payload,
        });
        toast.success('Package updated successfully');
      } else {
        await createPackage.mutateAsync(payload);
        toast.success('Package created successfully');
      }

      resetForm();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  async function toggleActive(id: number, isActive: boolean) {
    setError('');
    try {
      await updatePackage.mutateAsync({
        id,
        data: { is_active: !isActive },
      });
      toast.success(isActive ? 'Package deactivated' : 'Package activated');
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  async function archive(item: NonNullable<typeof packages.data>[number]) {
    const confirmed = window.confirm(
      `Archive "${item.name}"? It will no longer be available for new bookings. Existing slots and bookings will be preserved.`,
    );

    if (!confirmed) return;

    setError('');
    try {
      await archivePackage.mutateAsync(item.id);
      toast.success('Package archived successfully');

      if (editingId === item.id) {
        resetForm();
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6 sm:px-8">
      <div>
        <h1 className="text-xl font-semibold">Counselling Packages</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Create and manage counselling packages. Instructors manage their own
          packages, while Admin and Superadmin can manage all packages.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            {editingId !== null ? 'Edit package' : 'Create package'}
          </CardTitle>
          <CardDescription>
            Set the session duration and fee. Set the fee to 0 for a free package.
          </CardDescription>
        </CardHeader>

        <CardContent>
          <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1">
              <Label htmlFor="package-name">Package name</Label>
              <input
                id="package-name"
                required
                minLength={2}
                maxLength={120}
                value={name}
                onChange={event => setName(event.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2"
              />
            </div>

            <div className="space-y-1">
              <Label htmlFor="package-duration">Duration (minutes)</Label>
              <input
                id="package-duration"
                required
                type="number"
                min="1"
                max="240"
                value={duration}
                onChange={event => setDuration(event.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2"
              />
            </div>

            <div className="space-y-1">
              <Label htmlFor="package-price">Fee (BDT)</Label>
              <input
                id="package-price"
                required
                type="number"
                min="0"
                step="0.01"
                value={price}
                onChange={event => setPrice(event.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2"
              />
            </div>

            <div className="space-y-1">
              <Label htmlFor="package-description">Description (optional)</Label>
              <input
                id="package-description"
                value={description}
                onChange={event => setDescription(event.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2"
              />
            </div>

            {error && (
              <p className="text-sm text-destructive sm:col-span-2">{error}</p>
            )}

            <div className="flex flex-wrap gap-2 sm:col-span-2">
              <Button type="submit" disabled={isSaving}>
                {isSaving
                  ? 'Saving...'
                  : editingId !== null
                    ? 'Save changes'
                    : 'Create package'}
              </Button>

              {editingId !== null && (
                <Button type="button" variant="outline" onClick={resetForm}>
                  Cancel edit
                </Button>
              )}
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Existing packages</CardTitle>
          <CardDescription>
            Activate or deactivate packages, edit their details, or archive
            packages that are no longer needed.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-3">
          {packages.isLoading && (
            <p className="text-sm text-muted-foreground">Loading packages...</p>
          )}

          {packages.isError && (
            <p className="text-sm text-destructive">
              Could not load packages. Please refresh and try again.
            </p>
          )}

          {packages.data?.map(item => (
            <div
              key={item.id}
              className="flex flex-col justify-between gap-3 rounded-md border p-4 sm:flex-row sm:items-center"
            >
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="font-medium">{item.name}</p>
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs ${
                      item.is_active
                        ? 'bg-accent/15 text-foreground'
                        : 'bg-muted text-muted-foreground'
                    }`}
                  >
                    {item.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>

                <p className="mt-1 text-sm text-muted-foreground">
                  {item.duration_minutes} minutes ?{' '}
                  {Number(item.price) === 0
                    ? 'Free'
                    : `${item.currency} ${Number(item.price).toFixed(2)}`}
                </p>

                {item.description && (
                  <p className="mt-1 break-words text-sm text-muted-foreground">
                    {item.description}
                  </p>
                )}
              </div>

              <div className="flex shrink-0 flex-wrap gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => startEditing(item)}
                  disabled={isSaving || archivePackage.isPending}
                >
                  Edit
                </Button>

                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => toggleActive(item.id, item.is_active)}
                  disabled={updatePackage.isPending || archivePackage.isPending}
                >
                  {item.is_active ? 'Deactivate' : 'Activate'}
                </Button>

                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => archive(item)}
                  disabled={archivePackage.isPending || updatePackage.isPending}
                >
                  Archive
                </Button>
              </div>
            </div>
          ))}

          {!packages.isLoading &&
            !packages.isError &&
            !packages.data?.length && (
              <p className="text-sm text-muted-foreground">
                No packages have been configured yet.
              </p>
            )}
        </CardContent>
      </Card>
    </div>
  );
}
