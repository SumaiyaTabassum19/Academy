import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useState, type FormEvent } from 'react';
import { toast } from 'sonner';

import {
  adminScholarshipsQueryOptions,
  adminScholarshipApplicationsQueryOptions,
  useReviewScholarshipApplicationMutation,
  currentUserRolesQueryOptions,
  useCreateScholarshipMutation,
  useUpdateScholarshipMutation,
  useDeleteScholarshipMutation,
  useScholarshipPublishMutation,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import type {
  AdminScholarship,
  ScholarshipPayload,
  ScholarshipApplicationStatus,
} from '@/types/api';

export const Route = createFileRoute('/_authenticated/scholarships')({
  component: ScholarshipsPage,
});

type FormState = {
  title: string;
  slug: string;
  provider: string;
  country: string;
  summary: string;
  description: string;
  funding_type: string;
  opportunity_type: string;
  degree_levels: string;
  eligible_nationalities: string;
  fields_of_study: string;
  deadline: string;
  start_date: string;
  benefits: string;
  eligibility: string;
  required_documents: string;
  application_steps: string;
  faqs: string;
  application_url: string;
  official_url: string;
  is_featured: boolean;
  is_published: boolean;
};

const emptyForm: FormState = {
  title: '', slug: '', provider: '', country: '', summary: '', description: '',
  funding_type: '', opportunity_type: '', degree_levels: '',
  eligible_nationalities: '', fields_of_study: '', deadline: '', start_date: '',
  benefits: '', eligibility: '', required_documents: '', application_steps: '',
  faqs: '', application_url: '', official_url: '',
  is_featured: false, is_published: false,
};

const fieldClass = 'w-full rounded-md border border-input bg-background px-3 py-2 text-sm';
const labelClass = 'mb-1 block text-sm font-medium';

function toForm(item: AdminScholarship): FormState {
  return {
    title: item.title, slug: item.slug, provider: item.provider, country: item.country,
    summary: item.summary, description: item.description ?? '',
    funding_type: item.funding_type, opportunity_type: item.opportunity_type,
    degree_levels: item.degree_levels.join(', '),
    eligible_nationalities: item.eligible_nationalities.join(', '),
    fields_of_study: item.fields_of_study.join(', '),
    deadline: item.deadline ?? '', start_date: item.start_date ?? '',
    benefits: item.benefits.join('\n'), eligibility: item.eligibility.join('\n'),
    required_documents: item.required_documents.join('\n'),
    application_steps: item.application_steps.join('\n'),
    faqs: item.faqs.map(f => `${f.question} | ${f.answer}`).join('\n'),
    application_url: item.application_url ?? '', official_url: item.official_url ?? '',
    is_featured: item.is_featured, is_published: item.is_published,
  };
}

function ScholarshipFormField({
  label, value, onChange, multiline = false, required = false, placeholder = '',
}: {
  label: string; value: string; onChange: (value: string) => void;
  multiline?: boolean; required?: boolean; placeholder?: string;
}) {
  return (
    <label className="block">
      <span className={labelClass}>{label}{required ? ' *' : ''}</span>
      {multiline ? (
        <textarea className={fieldClass} rows={3} value={value}
          onChange={e => onChange(e.target.value)} placeholder={placeholder} required={required} />
      ) : (
        <input className={fieldClass} value={value}
          onChange={e => onChange(e.target.value)} placeholder={placeholder} required={required} />
      )}
    </label>
  );
}

function ScholarshipsPage() {
  const { data: roleData, isLoading: rolesLoading } = useQuery(currentUserRolesQueryOptions);
  const roles = roleData?.roles ?? [];
  const isAdmin = roles.includes('admin') || roles.includes('superadmin');

  const [search, setSearch] = useState('');
  const [form, setForm] = useState<FormState>(emptyForm);
  const [editing, setEditing] = useState<string | null>(null);

  const listQuery = useQuery({
    ...adminScholarshipsQueryOptions(search),
    enabled: isAdmin,
  });
  const createMutation = useCreateScholarshipMutation();
  const updateMutation = useUpdateScholarshipMutation();
  const deleteMutation = useDeleteScholarshipMutation();
  const publishMutation = useScholarshipPublishMutation();

  const applicationsQuery = useQuery({
    ...adminScholarshipApplicationsQueryOptions,
    enabled: isAdmin,
  });
  const reviewMutation = useReviewScholarshipApplicationMutation();

  const [reviewDrafts, setReviewDrafts] = useState<
    Record<string, { status: ScholarshipApplicationStatus; admin_notes: string }>
  >({});

  function getReviewDraft(application: {
    uuid: string;
    status: ScholarshipApplicationStatus;
    admin_notes: string | null;
  }) {
    return reviewDrafts[application.uuid] ?? {
      status: application.status,
      admin_notes: application.admin_notes ?? '',
    };
  }

  async function saveApplicationReview(uuid: string) {
    const draft = reviewDrafts[uuid];
    if (!draft) return;

    try {
      await reviewMutation.mutateAsync({
        uuid,
        data: {
          status: draft.status,
          admin_notes: draft.admin_notes.trim() || null,
        },
      });
      toast.success('Scholarship application review saved.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  const setField = (key: keyof FormState, value: string | boolean) =>
    setForm(current => ({ ...current, [key]: value }));

  const splitList = (value: string) =>
    value.split(/[,\n]/).map(v => v.trim()).filter(Boolean);

  const toPayload = (published: boolean): ScholarshipPayload => ({
    title: form.title.trim(),
    slug: form.slug.trim() || undefined,
    provider: form.provider.trim(),
    country: form.country.trim(),
    summary: form.summary.trim(),
    description: form.description.trim() || null,
    funding_type: form.funding_type.trim(),
    opportunity_type: form.opportunity_type.trim(),
    degree_levels: splitList(form.degree_levels),
    eligible_nationalities: splitList(form.eligible_nationalities),
    fields_of_study: splitList(form.fields_of_study),
    deadline: form.deadline || null,
    start_date: form.start_date || null,
    benefits: splitList(form.benefits),
    eligibility: splitList(form.eligibility),
    required_documents: splitList(form.required_documents),
    application_steps: splitList(form.application_steps),
    faqs: form.faqs.split('\n').map(line => {
      const [question, ...answer] = line.split('|');
      return { question: question?.trim() ?? '', answer: answer.join('|').trim() };
    }).filter(f => f.question && f.answer),
    application_url: form.application_url.trim() || null,
    official_url: form.official_url.trim() || null,
    is_featured: form.is_featured,
    is_published: published,
  });

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const published = form.is_published;
    const payload = toPayload(published);
    try {
      if (editing) {
        await updateMutation.mutateAsync({ uuid: editing, data: payload });
        toast.success(published ? 'Scholarship updated and published.' : 'Scholarship updated.');
      } else {
        await createMutation.mutateAsync(payload);
        toast.success(published ? 'Scholarship published.' : 'Draft scholarship saved.');
      }
      setForm(emptyForm);
      setEditing(null);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  function edit(item: AdminScholarship) {
    setEditing(item.uuid);
    setForm(toForm(item));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  async function remove(item: AdminScholarship) {
    if (!window.confirm(`Delete "${item.title}"?`)) return;
    try {
      await deleteMutation.mutateAsync(item.uuid);
      if (editing === item.uuid) {
        setEditing(null);
        setForm(emptyForm);
      }
      toast.success('Scholarship deleted.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function togglePublish(item: AdminScholarship) {
    try {
      await publishMutation.mutateAsync({ uuid: item.uuid, publish: !item.is_published });
      toast.success(item.is_published ? 'Scholarship unpublished.' : 'Scholarship published.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  if (rolesLoading) return <div className="p-6">Loading access...</div>;
  if (!isAdmin) return <div className="p-6">You do not have permission to manage scholarships.</div>;

  const items = listQuery.data?.items ?? [];

  return (
    <div className="space-y-6 p-4 md:p-6">
      <div>
        <h1 className="text-2xl font-bold">Scholarship Management</h1>
        <p className="text-sm text-muted-foreground">Create, edit, publish and manage public scholarship listings.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{editing ? 'Edit Scholarship' : 'Add Scholarship'}</CardTitle>
          <CardDescription>Required fields are marked with an asterisk. Separate list values with commas or new lines. Enter FAQs as Question | Answer, one per line.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={save} className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <ScholarshipFormField label="Title" value={form.title} onChange={v => setField('title', v)} required />
              <ScholarshipFormField label="Slug (optional)" value={form.slug} onChange={v => setField('slug', v)} placeholder="auto-generated-from-title" />
              <ScholarshipFormField label="Provider / Organization" value={form.provider} onChange={v => setField('provider', v)} required />
              <ScholarshipFormField label="Country" value={form.country} onChange={v => setField('country', v)} required />
              <ScholarshipFormField label="Funding Type" value={form.funding_type} onChange={v => setField('funding_type', v)} required />
              <ScholarshipFormField label="Opportunity Type" value={form.opportunity_type} onChange={v => setField('opportunity_type', v)} required />
              <ScholarshipFormField label="Degree Levels" value={form.degree_levels} onChange={v => setField('degree_levels', v)} placeholder="BSc, MSc, Ph.D" />
              <ScholarshipFormField label="Eligible Nationalities" value={form.eligible_nationalities} onChange={v => setField('eligible_nationalities', v)} />
              <ScholarshipFormField label="Fields of Study" value={form.fields_of_study} onChange={v => setField('fields_of_study', v)} />
              <ScholarshipFormField label="Deadline (YYYY-MM-DD)" value={form.deadline} onChange={v => setField('deadline', v)} placeholder="2027-03-31" />
              <ScholarshipFormField label="Start Date (YYYY-MM-DD)" value={form.start_date} onChange={v => setField('start_date', v)} placeholder="2027-09-01" />
              <ScholarshipFormField label="Application URL" value={form.application_url} onChange={v => setField('application_url', v)} />
              <ScholarshipFormField label="Official Source URL" value={form.official_url} onChange={v => setField('official_url', v)} />
            </div>

            <ScholarshipFormField label="Summary" value={form.summary} onChange={v => setField('summary', v)} multiline required />
            <ScholarshipFormField label="Full Description" value={form.description} onChange={v => setField('description', v)} multiline />
            <div className="grid gap-4 md:grid-cols-2">
              <ScholarshipFormField label="Benefits (one per line)" value={form.benefits} onChange={v => setField('benefits', v)} multiline />
              <ScholarshipFormField label="Eligibility (one per line)" value={form.eligibility} onChange={v => setField('eligibility', v)} multiline />
              <ScholarshipFormField label="Required Documents (one per line)" value={form.required_documents} onChange={v => setField('required_documents', v)} multiline />
              <ScholarshipFormField label="Application Steps (one per line)" value={form.application_steps} onChange={v => setField('application_steps', v)} multiline />
            </div>
            <ScholarshipFormField label="FAQs (Question | Answer, one per line)" value={form.faqs} onChange={v => setField('faqs', v)} multiline />

            <div className="flex flex-wrap gap-6">
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={form.is_featured} onChange={e => setField('is_featured', e.target.checked)} />
                Featured Scholarship
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={form.is_published} onChange={e => setField('is_published', e.target.checked)} />
                Publish immediately
              </label>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button type="submit" disabled={createMutation.isPending || updateMutation.isPending}>
                {editing ? 'Update Scholarship' : 'Save Scholarship'}
              </Button>
              <Button type="button" variant="outline" onClick={() => { setEditing(null); setForm(emptyForm); }}>
                Clear Form
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Scholarships ({listQuery.data?.total ?? 0})</CardTitle>
          <CardDescription>Draft and published scholarships are listed here. Deleted records are hidden.</CardDescription>
          <input className={fieldClass} placeholder="Search title, provider or country..." value={search} onChange={e => setSearch(e.target.value)} />
        </CardHeader>
        <CardContent className="space-y-3">
          {listQuery.isLoading ? <p>Loading scholarships...</p> : null}
          {listQuery.isError ? <p className="text-sm text-destructive">Could not load scholarships.</p> : null}
          {!listQuery.isLoading && items.length === 0 ? <p className="text-sm text-muted-foreground">No scholarships found. Add your first scholarship above.</p> : null}
          {items.map(item => (
            <div key={item.uuid} className="flex flex-col gap-3 rounded-lg border p-4 md:flex-row md:items-center md:justify-between">
              <div className="min-w-0">
                <p className="font-semibold">{item.title}</p>
                <p className="text-sm text-muted-foreground">{item.provider} · {item.country} · {item.funding_type}</p>
                <p className="mt-1 text-xs">{item.is_published ? 'Published' : 'Draft'}{item.is_featured ? ' · Featured' : ''}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button type="button" size="sm" variant="outline" onClick={() => edit(item)}>Edit</Button>
                <Button type="button" size="sm" variant="outline" onClick={() => togglePublish(item)}>
                  {item.is_published ? 'Unpublish' : 'Publish'}
                </Button>
                <Button type="button" size="sm" variant="destructive" onClick={() => remove(item)}>Delete</Button>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Scholarship Applications ({applicationsQuery.data?.length ?? 0})</CardTitle>
          <CardDescription>
            Review student applications, update application status and leave internal admin notes.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {applicationsQuery.isLoading ? (
            <p className="text-sm text-muted-foreground">Loading scholarship applications...</p>
          ) : null}

          {applicationsQuery.isError ? (
            <p className="text-sm text-destructive">
              Could not load applications. Check your Admin/Superadmin access and API connection.
            </p>
          ) : null}

          {!applicationsQuery.isLoading && applicationsQuery.data?.length === 0 ? (
            <p className="text-sm text-muted-foreground">No student applications have been submitted yet.</p>
          ) : null}

          {applicationsQuery.data?.map(application => {
            const draft = getReviewDraft(application);

            return (
              <div key={application.uuid} className="space-y-3 rounded-lg border p-4">
                <div className="flex flex-col gap-2 md:flex-row md:items-start md:justify-between">
                  <div className="min-w-0">
                    <p className="font-semibold">{application.full_name}</p>
                    <p className="text-sm text-muted-foreground">
                      {application.scholarship_title}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {application.email} · {application.phone_number}
                    </p>
                  </div>
                  <span className="w-fit rounded-full bg-muted px-3 py-1 text-xs font-medium">
                    {application.status.replaceAll('_', ' ')}
                  </span>
                </div>

                <div className="grid gap-3 text-sm md:grid-cols-2">
                  <p><strong>Education:</strong> {application.education_level}</p>
                  <p><strong>Institution:</strong> {application.institution}</p>
                  <p><strong>Field of Study:</strong> {application.field_of_study}</p>
                  <p><strong>Graduation Year:</strong> {application.graduation_year}</p>
                  <p className="md:col-span-2">
                    <strong>Submitted:</strong>{' '}
                    {new Date(application.created_at).toLocaleString()}
                  </p>
                </div>

                <div className="rounded-md bg-muted/50 p-3">
                  <p className="mb-1 text-sm font-semibold">Motivation Statement</p>
                  <p className="whitespace-pre-wrap text-sm">{application.motivation_statement}</p>
                </div>

                <div className="grid gap-3 md:grid-cols-2">
                  <label className="block">
                    <span className={labelClass}>Application Status</span>
                    <select
                      className={fieldClass}
                      value={draft.status}
                      onChange={event => setReviewDrafts(current => ({
                        ...current,
                        [application.uuid]: {
                          ...getReviewDraft(application),
                          status: event.target.value as ScholarshipApplicationStatus,
                        },
                      }))}
                    >
                      <option value="submitted">Submitted</option>
                      <option value="under_review">Under Review</option>
                      <option value="shortlisted">Shortlisted</option>
                      <option value="accepted">Accepted</option>
                      <option value="rejected">Rejected</option>
                    </select>
                  </label>

                  <label className="block">
                    <span className={labelClass}>Admin Notes (Internal)</span>
                    <textarea
                      className={fieldClass}
                      rows={3}
                      value={draft.admin_notes}
                      placeholder="Write internal review notes..."
                      onChange={event => setReviewDrafts(current => ({
                        ...current,
                        [application.uuid]: {
                          ...getReviewDraft(application),
                          admin_notes: event.target.value,
                        },
                      }))}
                    />
                  </label>
                </div>

                <div className="flex justify-end">
                  <Button
                    type="button"
                    size="sm"
                    disabled={reviewMutation.isPending}
                    onClick={() => saveApplicationReview(application.uuid)}
                  >
                    Save Review
                  </Button>
                </div>
              </div>
            );
          })}
        </CardContent>
      </Card>
    </div>
  );
}

