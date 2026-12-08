import { createFileRoute } from '@tanstack/react-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { api, getApiErrorMessage } from '@/lib/api';
import type { ApiResponse } from '@/types/api';

export const Route = createFileRoute('/_authenticated/career-applications')({
  component: CareerApplicationsPage,
});

type Application = {
  uuid: string;
  job_uuid: string;
  job_title: string;
  job_slug: string;
  full_name: string;
  email: string;
  phone: string;
  portfolio_url: string | null;
  cover_letter: string;
  resume_filename: string;
  resume_size_bytes: number;
  status: string;
  admin_notes: string | null;
  created_at: string;
  updated_at: string;
};

type ApplicationList = {
  items: Application[];
  total: number;
  offset: number;
  limit: number;
};

const statuses = ['received', 'reviewing', 'shortlisted', 'interview', 'selected', 'rejected'];

const inputClass =
  'w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-primary';

function CareerApplicationsPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedUuid, setSelectedUuid] = useState<string | null>(null);
  const [reviewStatus, setReviewStatus] = useState('received');
  const [adminNotes, setAdminNotes] = useState('');

  const listQuery = useQuery({
    queryKey: ['career-applications', search, statusFilter],
    queryFn: async () => {
      const params = new URLSearchParams({ offset: '0', limit: '100' });
      if (search.trim()) params.set('search', search.trim());
      if (statusFilter) params.set('status', statusFilter);
      const response = await api.get<ApiResponse<ApplicationList>>(
        `/career-applications?${params.toString()}`,
      );
      return response.data.data;
    },
  });

  const detailQuery = useQuery({
    queryKey: ['career-application', selectedUuid],
    enabled: Boolean(selectedUuid),
    queryFn: async () => {
      const response = await api.get<ApiResponse<Application>>(
        `/career-applications/${selectedUuid}`,
      );
      return response.data.data;
    },
  });

  useEffect(() => {
    if (detailQuery.data) {
      setReviewStatus(detailQuery.data.status);
      setAdminNotes(detailQuery.data.admin_notes ?? '');
    }
  }, [detailQuery.data]);

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ['career-applications'] });
    if (selectedUuid) {
      await queryClient.invalidateQueries({ queryKey: ['career-application', selectedUuid] });
    }
  };

  const reviewMutation = useMutation({
    mutationFn: async () => {
      if (!selectedUuid) throw new Error('Select an application first.');
      return api.patch(`/career-applications/${selectedUuid}`, {
        status: reviewStatus,
        admin_notes: adminNotes,
      });
    },
    onSuccess: async () => {
      toast.success('Application review updated.');
      await refresh();
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  async function downloadResume(application: Application) {
    try {
      const response = await api.get(
        `/career-applications/${application.uuid}/resume`,
        { responseType: 'blob' },
      );
      const blobUrl = URL.createObjectURL(response.data);
      const anchor = document.createElement('a');
      anchor.href = blobUrl;
      anchor.download = application.resume_filename || 'resume';
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(blobUrl);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  const applications = listQuery.data?.items ?? [];
  const selected = detailQuery.data;

  return (
    <div className="space-y-6 p-4 md:p-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Career Applications</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Review candidates, download resumes and manage recruitment progress.
        </p>
      </div>

      <div className="flex flex-wrap gap-3">
        <input
          className={`${inputClass} max-w-sm`}
          placeholder="Search applicant name or email..."
          value={search}
          onChange={event => setSearch(event.target.value)}
        />
        <select className={`${inputClass} max-w-48`} value={statusFilter} onChange={event => setStatusFilter(event.target.value)}>
          <option value="">All statuses</option>
          {statuses.map(status => <option key={status} value={status}>{status}</option>)}
        </select>
      </div>

      <section className="overflow-hidden rounded-xl border border-border bg-card">
        {listQuery.isLoading ? (
          <p className="p-6 text-sm text-muted-foreground">Loading applications...</p>
        ) : listQuery.isError ? (
          <p className="p-6 text-sm text-destructive">Could not load applications. {getApiErrorMessage(listQuery.error)}</p>
        ) : applications.length === 0 ? (
          <p className="p-8 text-center text-sm text-muted-foreground">No applications found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-muted text-muted-foreground">
                <tr><th className="p-3">Applicant</th><th className="p-3">Position</th><th className="p-3">Contact</th><th className="p-3">Status</th><th className="p-3">Applied</th><th className="p-3">Action</th></tr>
              </thead>
              <tbody>
                {applications.map(application => (
                  <tr key={application.uuid} className="border-t border-border">
                    <td className="p-3 font-semibold text-foreground">{application.full_name}</td>
                    <td className="p-3">{application.job_title}</td>
                    <td className="p-3"><div>{application.email}</div><div className="text-xs text-muted-foreground">{application.phone}</div></td>
                    <td className="p-3"><span className="rounded-full bg-muted px-2 py-1 text-xs">{application.status}</span></td>
                    <td className="p-3">{new Date(application.created_at).toLocaleDateString()}</td>
                    <td className="p-3"><button onClick={() => setSelectedUuid(application.uuid)} className="font-medium text-primary hover:underline">Review</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="border-t border-border p-3 text-xs text-muted-foreground">
              Showing {applications.length} of {listQuery.data?.total ?? 0} applications
            </div>
          </div>
        )}
      </section>

      {selectedUuid && (
        <section className="space-y-4 rounded-xl border border-border bg-card p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-lg font-semibold text-foreground">Applicant Review</h2>
            <button onClick={() => setSelectedUuid(null)} className="text-sm text-muted-foreground hover:text-foreground">Close Details</button>
          </div>

          {detailQuery.isLoading ? (
            <p className="text-sm text-muted-foreground">Loading applicant details...</p>
          ) : detailQuery.isError ? (
            <p className="text-sm text-destructive">{getApiErrorMessage(detailQuery.error)}</p>
          ) : selected ? (
            <>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div><p className="text-xs text-muted-foreground">Applicant</p><p className="font-semibold">{selected.full_name}</p></div>
                <div><p className="text-xs text-muted-foreground">Position</p><p className="font-semibold">{selected.job_title}</p></div>
                <div><p className="text-xs text-muted-foreground">Email</p><a className="text-primary hover:underline" href={`mailto:${selected.email}`}>{selected.email}</a></div>
                <div><p className="text-xs text-muted-foreground">Phone</p><a className="text-primary hover:underline" href={`tel:${selected.phone}`}>{selected.phone}</a></div>
                <div><p className="text-xs text-muted-foreground">Portfolio / LinkedIn</p>{selected.portfolio_url ? <a className="break-all text-primary hover:underline" href={selected.portfolio_url} target="_blank" rel="noreferrer">{selected.portfolio_url}</a> : '—'}</div>
                <div><p className="text-xs text-muted-foreground">Submitted</p><p>{new Date(selected.created_at).toLocaleString()}</p></div>
              </div>

              <div>
                <h3 className="mb-2 text-sm font-semibold">Cover Letter</h3>
                <div className="whitespace-pre-wrap rounded-lg bg-muted p-4 text-sm">{selected.cover_letter}</div>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <button onClick={() => downloadResume(selected)} className="rounded-lg border border-border px-4 py-2 text-sm font-medium hover:bg-muted">
                  Download Resume: {selected.resume_filename}
                </button>
                <span className="text-xs text-muted-foreground">
                  {Math.max(1, Math.round(selected.resume_size_bytes / 1024))} KB
                </span>
              </div>

              <div className="grid grid-cols-1 gap-4 border-t border-border pt-4 md:grid-cols-2">
                <label className="block text-sm font-medium">
                  Application Status
                  <select className={`${inputClass} mt-1`} value={reviewStatus} onChange={event => setReviewStatus(event.target.value)}>
                    {statuses.map(status => <option key={status} value={status}>{status}</option>)}
                  </select>
                </label>
                <label className="block text-sm font-medium">
                  Admin Notes
                  <textarea className={`${inputClass} mt-1`} rows={4} maxLength={10000} value={adminNotes} onChange={event => setAdminNotes(event.target.value)} placeholder="Internal recruitment notes..." />
                </label>
              </div>

              <button
                disabled={reviewMutation.isPending}
                onClick={() => reviewMutation.mutate()}
                className="rounded-lg bg-primary px-5 py-2 text-sm font-semibold text-primary-foreground disabled:opacity-50"
              >
                {reviewMutation.isPending ? 'Saving...' : 'Save Review'}
              </button>
            </>
          ) : null}
        </section>
      )}
    </div>
  );
}