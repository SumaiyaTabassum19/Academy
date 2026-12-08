import { createFileRoute } from '@tanstack/react-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { toast } from 'sonner';
import { api, getApiErrorMessage } from '@/lib/api';
import type { ApiResponse } from '@/types/api';

export const Route = createFileRoute('/_authenticated/career-jobs')({
  component: CareerJobsPage,
});

type Job = {
  id: number;
  uuid: string;
  slug: string;
  title: string;
  department: string;
  employment_type: string;
  location: string;
  workplace_type: string;
  salary_range: string | null;
  summary: string;
  description: string;
  responsibilities: string;
  requirements: string;
  benefits: string | null;
  application_deadline: string | null;
  status: string;
  created_at: string;
};

type JobList = {
  items: Job[];
  total: number;
  offset: number;
  limit: number;
};

type JobForm = {
  title: string;
  slug: string;
  department: string;
  employment_type: string;
  location: string;
  workplace_type: string;
  salary_range: string;
  summary: string;
  description: string;
  responsibilities: string;
  requirements: string;
  benefits: string;
  application_deadline: string;
  status: string;
};

const emptyForm: JobForm = {
  title: '',
  slug: '',
  department: '',
  employment_type: 'Full-time',
  location: '',
  workplace_type: 'onsite',
  salary_range: '',
  summary: '',
  description: '',
  responsibilities: '',
  requirements: '',
  benefits: '',
  application_deadline: '',
  status: 'draft',
};

const inputClass =
  'w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-primary';
const labelClass = 'mb-1 block text-sm font-medium text-foreground';

function CareerJobsPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [editing, setEditing] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState<JobForm>(emptyForm);

  const jobsQuery = useQuery({
    queryKey: ['career-jobs', search, statusFilter],
    queryFn: async () => {
      const params = new URLSearchParams({ offset: '0', limit: '100' });
      if (search.trim()) params.set('search', search.trim());
      if (statusFilter) params.set('status', statusFilter);
      const response = await api.get<ApiResponse<JobList>>(
        `/career?${params.toString()}`,
      );
      return response.data.data;
    },
  });

  const refresh = () =>
    queryClient.invalidateQueries({ queryKey: ['career-jobs'] });

  const saveMutation = useMutation({
    mutationFn: async () => {
      const payload = {
        ...form,
        slug: form.slug.trim() || null,
        salary_range: form.salary_range.trim() || null,
        benefits: form.benefits.trim() || null,
        application_deadline: form.application_deadline || null,
      };
      if (editing) {
        return api.patch(`/career/${editing}`, payload);
      }
      return api.post('/career', payload);
    },
    onSuccess: async () => {
      toast.success(editing ? 'Job updated successfully.' : 'Job created successfully.');
      setFormOpen(false);
      setEditing(null);
      setForm(emptyForm);
      await refresh();
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const actionMutation = useMutation({
    mutationFn: async ({ uuid, action }: { uuid: string; action: string }) => {
      if (action === 'delete') return api.delete(`/career/${uuid}`);
      return api.post(`/career/${uuid}/${action}`);
    },
    onSuccess: async () => {
      toast.success('Job updated successfully.');
      await refresh();
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  function startEdit(job: Job) {
    setEditing(job.uuid);
    setForm({
      title: job.title,
      slug: job.slug,
      department: job.department,
      employment_type: job.employment_type,
      location: job.location,
      workplace_type: job.workplace_type,
      salary_range: job.salary_range ?? '',
      summary: job.summary,
      description: job.description,
      responsibilities: job.responsibilities,
      requirements: job.requirements,
      benefits: job.benefits ?? '',
      application_deadline: job.application_deadline ?? '',
      status: job.status,
    });
    setFormOpen(true);
  }

  function startCreate() {
    setEditing(null);
    setForm(emptyForm);
    setFormOpen(true);
  }

  function update<K extends keyof JobForm>(key: K, value: JobForm[K]) {
    setForm(current => ({ ...current, [key]: value }));
  }

  const jobs = jobsQuery.data?.items ?? [];

  return (
    <div className="space-y-6 p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Career Jobs</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Create and manage vacancies published on the public website.
          </p>
        </div>
        <button onClick={startCreate} className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground">
          + Add Job
        </button>
      </div>

      <div className="flex flex-wrap gap-3">
        <input
          className={`${inputClass} max-w-sm`}
          placeholder="Search job title or department..."
          value={search}
          onChange={event => setSearch(event.target.value)}
        />
        <select className={`${inputClass} max-w-48`} value={statusFilter} onChange={event => setStatusFilter(event.target.value)}>
          <option value="">All statuses</option>
          <option value="draft">Draft</option>
          <option value="published">Published</option>
          <option value="closed">Closed</option>
        </select>
      </div>

      {formOpen && (
        <section className="rounded-xl border border-border bg-card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-foreground">
              {editing ? 'Edit Career Job' : 'Create Career Job'}
            </h2>
            <button className="text-sm text-muted-foreground" onClick={() => setFormOpen(false)}>Close</button>
          </div>

          <form
            className="grid grid-cols-1 gap-4 md:grid-cols-2"
            onSubmit={event => {
              event.preventDefault();
              saveMutation.mutate();
            }}
          >
            <label className={labelClass}>Job Title *
              <input required minLength={2} className={inputClass} value={form.title} onChange={e => update('title', e.target.value)} />
            </label>
            <label className={labelClass}>URL Slug
              <input className={inputClass} placeholder="Auto-generated if empty" value={form.slug} onChange={e => update('slug', e.target.value)} />
            </label>
            <label className={labelClass}>Department *
              <input required minLength={2} className={inputClass} value={form.department} onChange={e => update('department', e.target.value)} />
            </label>
            <label className={labelClass}>Employment Type *
              <select required className={inputClass} value={form.employment_type} onChange={e => update('employment_type', e.target.value)}>
                <option>Full-time</option><option>Part-time</option><option>Contract</option><option>Internship</option><option>Freelance</option>
              </select>
            </label>
            <label className={labelClass}>Location *
              <input required minLength={2} className={inputClass} value={form.location} onChange={e => update('location', e.target.value)} />
            </label>
            <label className={labelClass}>Workplace Type
              <select className={inputClass} value={form.workplace_type} onChange={e => update('workplace_type', e.target.value)}>
                <option value="onsite">On-site</option><option value="remote">Remote</option><option value="hybrid">Hybrid</option>
              </select>
            </label>
            <label className={labelClass}>Salary Range
              <input className={inputClass} value={form.salary_range} onChange={e => update('salary_range', e.target.value)} />
            </label>
            <label className={labelClass}>Application Deadline
              <input type="date" className={inputClass} value={form.application_deadline} onChange={e => update('application_deadline', e.target.value)} />
            </label>
            <label className={`${labelClass} md:col-span-2`}>Short Summary *
              <textarea required minLength={10} maxLength={1000} rows={2} className={inputClass} value={form.summary} onChange={e => update('summary', e.target.value)} />
            </label>
            <label className={`${labelClass} md:col-span-2`}>Full Description *
              <textarea required minLength={10} rows={5} className={inputClass} value={form.description} onChange={e => update('description', e.target.value)} />
            </label>
            <label className={labelClass}>Responsibilities *
              <textarea required minLength={10} rows={5} className={inputClass} value={form.responsibilities} onChange={e => update('responsibilities', e.target.value)} />
            </label>
            <label className={labelClass}>Requirements *
              <textarea required minLength={10} rows={5} className={inputClass} value={form.requirements} onChange={e => update('requirements', e.target.value)} />
            </label>
            <label className={`${labelClass} md:col-span-2`}>Benefits
              <textarea rows={3} className={inputClass} value={form.benefits} onChange={e => update('benefits', e.target.value)} />
            </label>
            <label className={labelClass}>Initial Status
              <select className={inputClass} value={form.status} onChange={e => update('status', e.target.value)}>
                <option value="draft">Draft</option><option value="published">Published</option><option value="closed">Closed</option>
              </select>
            </label>
            <div className="flex items-end gap-2">
              <button disabled={saveMutation.isPending} className="rounded-lg bg-primary px-5 py-2 text-sm font-semibold text-primary-foreground disabled:opacity-50">
                {saveMutation.isPending ? 'Saving...' : editing ? 'Save Changes' : 'Create Job'}
              </button>
              <button type="button" onClick={() => setFormOpen(false)} className="rounded-lg border border-border px-4 py-2 text-sm">Cancel</button>
            </div>
          </form>
        </section>
      )}

      <section className="overflow-hidden rounded-xl border border-border bg-card">
        {jobsQuery.isLoading ? (
          <p className="p-6 text-sm text-muted-foreground">Loading career jobs...</p>
        ) : jobsQuery.isError ? (
          <p className="p-6 text-sm text-destructive">Could not load jobs. {getApiErrorMessage(jobsQuery.error)}</p>
        ) : jobs.length === 0 ? (
          <p className="p-8 text-center text-sm text-muted-foreground">No career jobs found. Create your first vacancy.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-muted text-muted-foreground">
                <tr><th className="p-3">Position</th><th className="p-3">Department</th><th className="p-3">Type</th><th className="p-3">Status</th><th className="p-3">Deadline</th><th className="p-3">Actions</th></tr>
              </thead>
              <tbody>
                {jobs.map(job => (
                  <tr key={job.uuid} className="border-t border-border">
                    <td className="p-3"><div className="font-semibold text-foreground">{job.title}</div><div className="text-xs text-muted-foreground">/{job.slug}</div></td>
                    <td className="p-3">{job.department}</td>
                    <td className="p-3">{job.employment_type}</td>
                    <td className="p-3"><span className="rounded-full bg-muted px-2 py-1 text-xs">{job.status}</span></td>
                    <td className="p-3">{job.application_deadline || '—'}</td>
                    <td className="p-3">
                      <div className="flex flex-wrap gap-2">
                        <button onClick={() => startEdit(job)} className="text-primary hover:underline">Edit</button>
                        {job.status !== 'published' && <button disabled={actionMutation.isPending} onClick={() => actionMutation.mutate({ uuid: job.uuid, action: 'publish' })} className="text-primary hover:underline">Publish</button>}
                        {job.status !== 'closed' && <button disabled={actionMutation.isPending} onClick={() => actionMutation.mutate({ uuid: job.uuid, action: 'close' })} className="text-muted-foreground hover:underline">Close</button>}
                        <button disabled={actionMutation.isPending} onClick={() => { if (window.confirm(`Delete "${job.title}"?`)) actionMutation.mutate({ uuid: job.uuid, action: 'delete' }); }} className="text-destructive hover:underline">Delete</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="border-t border-border p-3 text-xs text-muted-foreground">
              Showing {jobs.length} of {jobsQuery.data?.total ?? 0} jobs
            </div>
          </div>
        )}
      </section>
    </div>
  );
}