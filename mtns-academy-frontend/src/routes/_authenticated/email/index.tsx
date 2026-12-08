import { useState, type FormEvent } from 'react';
import { createFileRoute } from '@tanstack/react-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';

import { api, getApiErrorMessage } from '@/lib/api';
import type { ApiResponse } from '@/types/api';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';

type ProviderType = 'gmail' | 'custom_smtp';
type SecurityMode = 'starttls' | 'ssl' | 'none';
type ProviderRole = 'primary' | 'backup' | 'none';

interface EmailProvider {
  uuid: string;
  provider_type: ProviderType | 'outlook' | 'zoho';
  display_name: string;
  host: string;
  port: number;
  username: string;
  from_email: string;
  from_name: string | null;
  security_mode: SecurityMode;
  enabled: boolean;
  role: ProviderRole;
  password_configured: boolean;
}

interface ProviderForm {
  provider_type: ProviderType;
  display_name: string;
  host: string;
  port: string;
  username: string;
  password: string;
  from_email: string;
  from_name: string;
  security_mode: SecurityMode;
  enabled: boolean;
  role: ProviderRole;
}

const emptyForm = (): ProviderForm => ({
  provider_type: 'gmail',
  display_name: '',
  host: 'smtp.gmail.com',
  port: '587',
  username: '',
  password: '',
  from_email: '',
  from_name: '',
  security_mode: 'starttls',
  enabled: true,
  role: 'none',
});

const inputClass =
  'w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring';
const labelClass = 'mb-1 block text-sm font-medium text-foreground';

export const Route = createFileRoute('/_authenticated/email/')({
  component: EmailProvidersPage,
});

function EmailProvidersPage() {
  const queryClient = useQueryClient();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editing, setEditing] = useState<EmailProvider | null>(null);
  const [form, setForm] = useState<ProviderForm>(emptyForm());

  const providersQuery = useQuery({
    queryKey: ['email', 'providers'],
    queryFn: async () => {
      const response = await api.get<
        ApiResponse<EmailProvider[] | { items: EmailProvider[] }>
      >('/email/providers');
      const payload = response.data.data;
      return Array.isArray(payload) ? payload : payload.items;
    },
  });

  const refresh = () =>
    queryClient.invalidateQueries({ queryKey: ['email', 'providers'] });

  const createMutation = useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const response = await api.post<ApiResponse<EmailProvider>>(
        '/email/providers',
        payload,
      );
      return response.data.data;
    },
    onSuccess: async () => {
      toast.success('Email provider created successfully');
      setDialogOpen(false);
      await refresh();
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const updateMutation = useMutation({
    mutationFn: async ({
      uuid,
      payload,
    }: {
      uuid: string;
      payload: Record<string, unknown>;
    }) => {
      const response = await api.patch<ApiResponse<EmailProvider>>(
        `/email/providers/${uuid}`,
        payload,
      );
      return response.data.data;
    },
    onSuccess: async () => {
      toast.success('Email provider updated successfully');
      setDialogOpen(false);
      await refresh();
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const deleteMutation = useMutation({
    mutationFn: async (uuid: string) => {
      await api.delete(`/email/providers/${uuid}`);
    },
    onSuccess: async () => {
      toast.success('Email provider deleted successfully');
      await refresh();
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const isSaving = createMutation.isPending || updateMutation.isPending;

  function openCreate() {
    setEditing(null);
    setForm(emptyForm());
    setDialogOpen(true);
  }

  function openEdit(provider: EmailProvider) {
    setEditing(provider);
    setForm({
      provider_type: provider.provider_type as ProviderType,
      display_name: provider.display_name,
      host: provider.host,
      port: String(provider.port),
      username: provider.username,
      password: '',
      from_email: provider.from_email,
      from_name: provider.from_name ?? '',
      security_mode: provider.security_mode,
      enabled: provider.enabled,
      role: provider.role,
    });
    setDialogOpen(true);
  }

  function updateField<K extends keyof ProviderForm>(
    key: K,
    value: ProviderForm[K],
  ) {
    setForm(current => ({ ...current, [key]: value }));
  }

  function handleProviderTypeChange(value: ProviderType) {
    setForm(current => ({
      ...current,
      provider_type: value,
      host: value === 'gmail' ? 'smtp.gmail.com' : '',
      port: '587',
      security_mode: 'starttls',
    }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const payload: Record<string, unknown> = {
      display_name: form.display_name.trim(),
      host: form.host.trim(),
      port: Number(form.port),
      username: form.username.trim(),
      from_email: form.from_email.trim(),
      from_name: form.from_name.trim() || null,
      security_mode: form.security_mode,
      enabled: form.enabled,
      role: form.role,
    };

    if (!editing) {
      if (!form.password.trim()) {
        toast.error('Password is required when creating a provider');
        return;
      }
      payload.provider_type = form.provider_type;
      payload.password = form.password;
      createMutation.mutate(payload);
      return;
    }

    // Empty password is intentionally omitted to preserve the saved password.
    if (form.password.trim()) payload.password = form.password;
    updateMutation.mutate({ uuid: editing.uuid, payload });
  }

  function handleDelete(provider: EmailProvider) {
    if (
      window.confirm(
        `Delete "${provider.display_name}"? This provider profile will be removed.`,
      )
    ) {
      deleteMutation.mutate(provider.uuid);
    }
  }

  const providers = (providersQuery.data ?? []).filter(
    provider =>
      provider.provider_type === 'gmail' ||
      provider.provider_type === 'custom_smtp',
  );

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">
            Email Providers
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage Gmail and Custom SMTP sender profiles.
          </p>
        </div>
        <Button onClick={openCreate}>Add Email Provider</Button>
      </div>

      {providersQuery.isLoading ? (
        <div className="rounded-lg border border-border p-6 text-sm text-muted-foreground">
          Loading email providers...
        </div>
      ) : providersQuery.isError ? (
        <div className="rounded-lg border border-destructive/40 p-6 text-sm text-destructive">
          {getApiErrorMessage(providersQuery.error)}
          <Button
            className="ml-3"
            variant="outline"
            onClick={() => providersQuery.refetch()}
          >
            Retry
          </Button>
        </div>
      ) : providers.length === 0 ? (
        <div className="rounded-lg border border-dashed border-border p-10 text-center">
          <h2 className="font-medium text-foreground">
            No email provider profiles
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Add a Gmail or Custom SMTP profile to configure email delivery.
          </p>
          <Button className="mt-4" onClick={openCreate}>
            Add your first provider
          </Button>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {providers.map(provider => (
            <div
              key={provider.uuid}
              className="rounded-lg border border-border bg-card p-5"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <h2 className="truncate font-semibold text-foreground">
                    {provider.display_name}
                  </h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {provider.provider_type === 'gmail'
                      ? 'Gmail'
                      : 'Custom SMTP'}
                  </p>
                </div>
                <span
                  className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                    provider.enabled
                      ? 'bg-accent/15 text-foreground'
                      : 'bg-muted text-muted-foreground'
                  }`}
                >
                  {provider.enabled ? 'Enabled' : 'Disabled'}
                </span>
              </div>

              <div className="mt-4 space-y-2 text-sm">
                <p className="break-all text-muted-foreground">
                  <span className="font-medium text-foreground">Host:</span>{' '}
                  {provider.host}:{provider.port}
                </p>
                <p className="break-all text-muted-foreground">
                  <span className="font-medium text-foreground">Username:</span>{' '}
                  {provider.username}
                </p>
                <p className="break-all text-muted-foreground">
                  <span className="font-medium text-foreground">Sender:</span>{' '}
                  {provider.from_email}
                </p>
                <p className="text-muted-foreground">
                  <span className="font-medium text-foreground">Role:</span>{' '}
                  {provider.role.toUpperCase()}
                </p>
                <p className="text-muted-foreground">
                  <span className="font-medium text-foreground">Password:</span>{' '}
                  {provider.password_configured ? 'Configured' : 'Not configured'}
                </p>
              </div>

              <div className="mt-5 flex gap-2">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => openEdit(provider)}
                >
                  Edit
                </Button>
                <Button
                  variant="destructive"
                  className="flex-1"
                  disabled={deleteMutation.isPending}
                  onClick={() => handleDelete(provider)}
                >
                  Delete
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-xl">
          <DialogHeader>
            <DialogTitle>
              {editing ? 'Edit Email Provider' : 'Add Email Provider'}
            </DialogTitle>
            <DialogDescription>
              Configure the SMTP connection and sender details.
            </DialogDescription>
          </DialogHeader>

          <form onSubmit={handleSubmit} className="space-y-4">
            {!editing && (
              <div>
                <label className={labelClass}>Provider Type</label>
                <select
                  className={inputClass}
                  value={form.provider_type}
                  onChange={event =>
                    handleProviderTypeChange(event.target.value as ProviderType)
                  }
                >
                  <option value="gmail">Gmail</option>
                  <option value="custom_smtp">Custom SMTP</option>
                </select>
              </div>
            )}

            {editing && (
              <div>
                <label className={labelClass}>Provider Type</label>
                <input
                  className={inputClass}
                  value={editing.provider_type === 'gmail' ? 'Gmail' : 'Custom SMTP'}
                  disabled
                />
              </div>
            )}

            <div>
              <label className={labelClass}>Display Name</label>
              <input
                className={inputClass}
                required
                value={form.display_name}
                onChange={event => updateField('display_name', event.target.value)}
                placeholder="e.g. MTNS Academy Gmail"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-[1fr_120px]">
              <div>
                <label className={labelClass}>SMTP Host</label>
                <input
                  className={inputClass}
                  required
                  value={form.host}
                  onChange={event => updateField('host', event.target.value)}
                  placeholder="smtp.example.com"
                />
              </div>
              <div>
                <label className={labelClass}>Port</label>
                <input
                  className={inputClass}
                  required
                  type="number"
                  min="1"
                  max="65535"
                  value={form.port}
                  onChange={event => updateField('port', event.target.value)}
                />
              </div>
            </div>

            <div>
              <label className={labelClass}>SMTP Username</label>
              <input
                className={inputClass}
                required
                value={form.username}
                onChange={event => updateField('username', event.target.value)}
                autoComplete="username"
              />
            </div>

            <div>
              <label className={labelClass}>
                SMTP Password {editing ? '(leave blank to keep current)' : ''}
              </label>
              <input
                className={inputClass}
                type="password"
                autoComplete="new-password"
                required={!editing}
                value={form.password}
                onChange={event => updateField('password', event.target.value)}
                placeholder={editing ? 'Saved password will be kept' : 'Enter SMTP password'}
              />
              {!editing && form.provider_type === 'gmail' && (
                <p className="mt-1 text-xs text-muted-foreground">
                  Use a Google App Password, not your normal Google account password.
                </p>
              )}
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className={labelClass}>From Email</label>
                <input
                  className={inputClass}
                  type="email"
                  required
                  value={form.from_email}
                  onChange={event => updateField('from_email', event.target.value)}
                  placeholder="noreply@example.com"
                />
              </div>
              <div>
                <label className={labelClass}>From Name</label>
                <input
                  className={inputClass}
                  value={form.from_name}
                  onChange={event => updateField('from_name', event.target.value)}
                  placeholder="MTNS Academy"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className={labelClass}>Security</label>
                <select
                  className={inputClass}
                  value={form.security_mode}
                  onChange={event =>
                    updateField('security_mode', event.target.value as SecurityMode)
                  }
                >
                  <option value="starttls">STARTTLS</option>
                  <option value="ssl">SSL/TLS</option>
                  <option value="none">None</option>
                </select>
              </div>
              <div>
                <label className={labelClass}>Provider Role</label>
                <select
                  className={inputClass}
                  value={form.role}
                  onChange={event =>
                    updateField('role', event.target.value as ProviderRole)
                  }
                >
                  <option value="none">None</option>
                  <option value="primary">Primary</option>
                  <option value="backup">Backup</option>
                </select>
              </div>
            </div>

            <label className="flex items-center gap-2 text-sm text-foreground">
              <input
                type="checkbox"
                checked={form.enabled}
                onChange={event => updateField('enabled', event.target.checked)}
                className="h-4 w-4"
              />
              Enable this provider
            </label>

            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => setDialogOpen(false)}
              >
                Cancel
              </Button>
              <Button type="submit" disabled={isSaving}>
                {isSaving
                  ? 'Saving...'
                  : editing
                    ? 'Save Changes'
                    : 'Create Provider'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
