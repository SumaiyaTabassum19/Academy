import { useState, type FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';

import {
  consultancyServicesManageQueryOptions,
  consultancyServicesQueryOptions,
  consultancyProfilesQueryOptions,
  useCreateConsultancyServiceMutation,
  useUpdateConsultancyServiceMutation,
  useDeleteConsultancyServiceMutation,
  useAssignConsultancyServiceMutation,
  useUnassignConsultancyServiceMutation,
  consultancyServiceAssignmentsQueryOptions,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import type { InstructorProfile } from '@/types/api';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';

type ApplicationQuestion = {
  key: string;
  label: string;
  type: 'text' | 'textarea' | 'dropdown' | 'radio' | 'checkbox' | 'date' | 'file';
  required: boolean;
  options?: string[];
};

type Service = {
  id: number;
  name: string;
  slug: string;
  category?: string | null;
  description?: string | null;
  default_fee?: string | number;
  currency?: string;
  application_questions?: ApplicationQuestion[];
  is_active: boolean;
  sort_order?: number;
  created_by_user_id?: number | null;
  assigned_instructors?: {
    profile_id: number;
    name: string;
    professional_title: string | null;
  }[];
};

type ServiceForm = {
  name: string;
  slug: string;
  category: string;
  description: string;
  default_fee: string;
  currency: string;
  sort_order: string;
  is_active: boolean;
  application_questions: ApplicationQuestion[];
};

const emptyForm: ServiceForm = {
  name: '',
  slug: '',
  category: 'General',
  description: '',
  default_fee: '0',
  currency: 'BDT',
  sort_order: '0',
  is_active: true,
  application_questions: [],
};

function normalizeAssignments(value: any): any[] {
  if (Array.isArray(value)) return value;
  if (Array.isArray(value?.items)) return value.items;
  if (Array.isArray(value?.assignments)) return value.assignments;
  return [];
}

function ServiceAssignments({
  service,
  profiles,
}: {
  service: Service;
  profiles: InstructorProfile[];
}) {
  const assignmentsQuery = useQuery(
    consultancyServiceAssignmentsQueryOptions(service.id),
  );
  const assignMutation = useAssignConsultancyServiceMutation();
  const unassignMutation = useUnassignConsultancyServiceMutation();
  const [profileId, setProfileId] = useState('');

  const assignments = normalizeAssignments(assignmentsQuery.data);
  const assignedIds = assignments.map((item) =>
    Number(item.instructor_profile_id ?? item.profile_id ?? item.id),
  );

  async function assign() {
    if (!profileId) return;
    try {
      await assignMutation.mutateAsync({
        serviceId: service.id,
        instructorProfileId: Number(profileId),
      });
      setProfileId('');
      toast.success('Instructor assigned to service.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function unassign(id: number) {
    try {
      await unassignMutation.mutateAsync({
        serviceId: service.id,
        instructorProfileId: id,
      });
      toast.success('Instructor unassigned.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  return (
    <div className="mt-4 space-y-3 rounded-md border p-3">
      <p className="text-sm font-semibold">Instructor assignments</p>
      {assignmentsQuery.isLoading ? (
        <p className="text-xs text-muted-foreground">Loading assignments...</p>
      ) : assignmentsQuery.isError ? (
        <p className="text-xs text-destructive">Could not load assignments.</p>
      ) : assignments.length === 0 ? (
        <p className="text-xs text-muted-foreground">No instructors assigned yet.</p>
      ) : (
        <div className="space-y-2">
          {assignments.map((assignment, index) => {
            const id = Number(
              assignment.instructor_profile_id ?? assignment.profile_id ?? assignment.id,
            );
            const profile = profiles.find((item) => item.id === id);
            const displayName =
              assignment.display_name ??
              assignment.instructor_name ??
              profile?.display_name ??
              `Instructor profile #${id}`;
            return (
              <div
                key={`${id}-${index}`}
                className="flex flex-wrap items-center justify-between gap-2 text-sm"
              >
                <span>{displayName}</span>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={unassignMutation.isPending || !Number.isFinite(id)}
                  onClick={() => void unassign(id)}
                >
                  Unassign
                </Button>
              </div>
            );
          })}
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        <select
          className="min-w-0 flex-1 rounded-md border border-input bg-background px-3 py-2 text-sm"
          value={profileId}
          onChange={(event) => setProfileId(event.target.value)}
        >
          <option value="">Select instructor profile</option>
          {profiles
            .filter((profile) => !assignedIds.includes(profile.id))
            .map((profile) => (
              <option key={profile.id} value={profile.id}>
                {profile.display_name} — {profile.professional_title}
              </option>
            ))}
        </select>
        <Button
          type="button"
          size="sm"
          disabled={!profileId || assignMutation.isPending}
          onClick={() => void assign()}
        >
          Assign
        </Button>
      </div>
    </div>
  );
}

export function ConsultancyServiceManager({
  isAdmin,
  isInstructor,
}: {
  isAdmin: boolean;
  isInstructor: boolean;
}) {
  const catalogQuery = useQuery(consultancyServicesQueryOptions);
  const manageQuery = useQuery(consultancyServicesManageQueryOptions);
  const profilesQuery = useQuery({
    ...consultancyProfilesQueryOptions(100),
    enabled: isAdmin,
  });

  const createMutation = useCreateConsultancyServiceMutation();
  const updateMutation = useUpdateConsultancyServiceMutation();
  const deleteMutation = useDeleteConsultancyServiceMutation();

  const [form, setForm] = useState<ServiceForm>(emptyForm);
  const [editingId, setEditingId] = useState<number | null>(null);

  const catalog: Service[] = (catalogQuery.data ?? []) as Service[];
  const manageable: Service[] = (manageQuery.data ?? []) as Service[];
  const profiles: InstructorProfile[] = profilesQuery.data?.items ?? [];
  const fieldClass =
    'w-full rounded-md border border-input bg-background px-3 py-2 text-sm';
  const labelClass = 'mb-1 block text-sm font-medium';

  function resetForm() {
    setForm(emptyForm);
    setEditingId(null);
  }

  function startEdit(service: Service) {
    setEditingId(service.id);
    setForm({
      name: service.name,
      slug: service.slug,
      category: service.category ?? 'General',
      description: service.description ?? '',
      default_fee: String(service.default_fee ?? 0),
      currency: service.currency ?? 'BDT',
      sort_order: String(service.sort_order ?? 0),
      is_active: service.is_active,
      application_questions: (service.application_questions ?? []).map((question) => ({
        ...question,
        options: question.options ?? [],
      })),
    });
  }

  function updateQuestion(index: number, changes: Partial<ApplicationQuestion>) {
    setForm((current) => ({
      ...current,
      application_questions: current.application_questions.map((question, i) =>
        i === index ? { ...question, ...changes } : question,
      ),
    }));
  }

  function addQuestion() {
    if (form.application_questions.length >= 30) {
      toast.error('A service can have at most 30 application questions.');
      return;
    }

    const index = form.application_questions.length + 1;
    setForm((current) => ({
      ...current,
      application_questions: [
        ...current.application_questions,
        {
          key: `question_${Date.now()}_${index}`,
          label: '',
          type: 'text',
          required: false,
          options: [],
        },
      ],
    }));
  }

  function removeQuestion(index: number) {
    setForm((current) => ({
      ...current,
      application_questions: current.application_questions.filter((_, i) => i !== index),
    }));
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const payload = {
      name: form.name.trim(),
      slug: form.slug.trim(),
      category: form.category.trim() || 'General',
      description: form.description.trim() || null,
      default_fee: Math.max(0, Number(form.default_fee) || 0),
      currency: form.currency.trim().toUpperCase() || 'BDT',
      sort_order: Number(form.sort_order) || 0,
      is_active: form.is_active,
      application_questions: form.application_questions
        .filter((question) => question.label.trim())
        .map((question) => ({
          ...question,
          label: question.label.trim(),
          options: ['dropdown', 'radio', 'checkbox'].includes(question.type)
            ? (question.options ?? []).filter(Boolean)
            : [],
        })),
    };
    try {
      if (editingId === null) {
        await createMutation.mutateAsync(payload);
        toast.success('Consultancy service created.');
      } else {
        await updateMutation.mutateAsync({ serviceId: editingId, data: payload });
        toast.success('Consultancy service updated.');
      }
      resetForm();
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function remove(service: Service) {
    if (!window.confirm(`Delete "${service.name}"?`)) return;
    try {
      await deleteMutation.mutateAsync(service.id);
      if (editingId === service.id) resetForm();
      toast.success('Consultancy service deleted.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  return (
    <section className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold">Consultancy Services</h2>
        <p className="text-sm text-muted-foreground">
          Manage Consultancy services separately from Counseling slots and bookings.
        </p>
      </div>

      <div className="space-y-4 rounded-xl border-2 border-primary/20 bg-muted/20 p-4 md:p-5">
        <div className="border-b pb-3">
          <h3 className="text-lg font-semibold">2. My Managed Consultancy Services</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage services created by you or assigned to you. Other instructors' services remain read-only.
          </p>
        </div>

      {(isAdmin || isInstructor) && (
        <Card>
          <CardHeader>
            <CardTitle>
              {editingId === null ? 'Create Consultancy service' : 'Edit Consultancy service'}
            </CardTitle>
            <CardDescription>
              Add a service students can select when submitting a Consultancy request.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(event) => void submit(event)} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                <label>
                  <span className={labelClass}>Service name</span>
                  <input
                    className={fieldClass}
                    value={form.name}
                    onChange={(event) => setForm({ ...form, name: event.target.value })}
                    minLength={2}
                    maxLength={180}
                    required
                  />
                </label>
                <label>
                  <span className={labelClass}>URL slug</span>
                  <input
                    className={fieldClass}
                    value={form.slug}
                    onChange={(event) => setForm({ ...form, slug: event.target.value })}
                    minLength={2}
                    maxLength={180}
                    placeholder="university-admission"
                    required
                  />
                </label>
                <label>
                  <span className={labelClass}>Category</span>
                  <input
                    className={fieldClass}
                    value={form.category}
                    onChange={(event) => setForm({ ...form, category: event.target.value })}
                    maxLength={100}
                  />
                </label>
                <label>
                  <span className={labelClass}>Sort order</span>
                  <input
                    className={fieldClass}
                    type="number"
                    value={form.sort_order}
                    onChange={(event) => setForm({ ...form, sort_order: event.target.value })}
                  />
                </label>
                <label>
                  <span className={labelClass}>Default Fee</span>
                  <input
                    className={fieldClass}
                    type="number"
                    min="0"
                    step="0.01"
                    value={form.default_fee}
                    onChange={(event) => setForm({ ...form, default_fee: event.target.value })}
                    placeholder="0"
                  />
                  <span className="text-xs text-muted-foreground">Set 0 for a free service.</span>
                </label>
                <label>
                  <span className={labelClass}>Currency</span>
                  <input
                    className={fieldClass}
                    type="text"
                    minLength={3}
                    maxLength={3}
                    value={form.currency}
                    onChange={(event) => setForm({ ...form, currency: event.target.value.toUpperCase() })}
                    placeholder="BDT"
                  />
                </label>
                <label className="md:col-span-2">
                  <span className={labelClass}>Description</span>
                  <textarea
                    className={`${fieldClass} min-h-24`}
                    value={form.description}
                    onChange={(event) => setForm({ ...form, description: event.target.value })}
                  />
                </label>
                <div className="space-y-3 md:col-span-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h4 className="text-sm font-semibold">Student application questions</h4>
                      <p className="text-xs text-muted-foreground">
                        Add service-specific questions. Maximum 30 questions.
                      </p>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={addQuestion}
                      disabled={form.application_questions.length >= 30}
                    >
                      Add question
                    </Button>
                  </div>

                  {form.application_questions.map((question, index) => (
                    <div key={question.key} className="space-y-3 rounded-lg border p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-medium">Question {index + 1}</span>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => removeQuestion(index)}
                        >
                          Remove
                        </Button>
                      </div>

                      <div className="grid gap-3 md:grid-cols-2">
                        <label>
                          <span className={labelClass}>Question label</span>
                          <input
                            className={fieldClass}
                            value={question.label}
                            maxLength={300}
                            placeholder="e.g. What is your intended study level?"
                            onChange={(event) =>
                              updateQuestion(index, { label: event.target.value })
                            }
                          />
                        </label>

                        <label>
                          <span className={labelClass}>Answer type</span>
                          <select
                            className={fieldClass}
                            value={question.type}
                            onChange={(event) =>
                              updateQuestion(index, {
                                type: event.target.value as ApplicationQuestion['type'],
                              })
                            }
                          >
                            <option value="text">Short text</option>
                            <option value="textarea">Long text</option>
                            <option value="dropdown">Dropdown</option>
                            <option value="radio">Radio</option>
                            <option value="checkbox">Checkbox</option>
                            <option value="date">Date</option>
                            <option value="file">File attachment</option>
                          </select>
                        </label>

                        {['dropdown', 'radio', 'checkbox'].includes(question.type) && (
                          <label className="md:col-span-2">
                            <span className={labelClass}>Options (comma-separated)</span>
                            <input
                              className={fieldClass}
                              defaultValue={(question.options ?? []).join(', ')}
                              placeholder="Undergraduate, Masters, PhD"
                              onBlur={(event) =>
                                updateQuestion(index, {
                                  options: event.currentTarget.value
                                    .split(',')
                                    .map((option) => option.trim())
                                    .filter(Boolean),
                                })
                              }
                            />
                          </label>
                        )}

                        <label className="flex items-center gap-2 text-sm">
                          <input
                            type="checkbox"
                            checked={question.required}
                            onChange={(event) =>
                              updateQuestion(index, { required: event.target.checked })
                            }
                          />
                          Required question
                        </label>
                      </div>
                    </div>
                  ))}

                  {form.application_questions.length === 0 && (
                    <p className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">
                      No additional questions. Students will complete the standard Consultancy application fields.
                    </p>
                  )}
                </div>

                <label className="flex items-center gap-2 text-sm md:col-span-2">
                  <input
                    type="checkbox"
                    checked={form.is_active}
                    onChange={(event) => setForm({ ...form, is_active: event.target.checked })}
                  />
                  Active — visible in the student service catalog
                </label>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  type="submit"
                  disabled={createMutation.isPending || updateMutation.isPending}
                >
                  {editingId === null ? 'Create service' : 'Save changes'}
                </Button>
                {editingId !== null && (
                  <Button type="button" variant="outline" onClick={resetForm}>
                    Cancel
                  </Button>
                )}
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>{isAdmin ? 'All Consultancy Services' : 'Services You Can Manage'}</CardTitle>
          <CardDescription>
            {isAdmin
              ? 'Manage service details, activation status, and instructor assignments.'
              : 'Only your own services and services assigned to you can be edited or deleted.'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {manageQuery.isLoading ? (
            <p className="text-sm text-muted-foreground">Loading manageable services...</p>
          ) : manageQuery.isError ? (
            <p className="text-sm text-destructive">Could not load manageable services.</p>
          ) : manageable.length === 0 ? (
            <p className="text-sm text-muted-foreground">No services available to manage yet.</p>
          ) : (
            manageable.map((service) => (
              <div key={service.id} className="rounded-lg border p-4">
                <div className="flex flex-col justify-between gap-3 md:flex-row md:items-start">
                  <div className="min-w-0">
                    <h3 className="font-semibold">{service.name}</h3>
                    <p className="text-xs text-muted-foreground">
                      {service.category || 'General'} · /{service.slug} ·{' '}
                      {service.is_active ? 'Active' : 'Inactive'}
                    </p>
                    {service.description && (
                      <p className="mt-2 text-sm text-muted-foreground">{service.description}</p>
                    )}
                  </div>
                  <div className="flex shrink-0 gap-2">
                    <Button type="button" size="sm" variant="outline" onClick={() => startEdit(service)}>
                      Edit
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="destructive"
                      disabled={deleteMutation.isPending}
                      onClick={() => void remove(service)}
                    >
                      Delete
                    </Button>
                  </div>
                </div>
                {isAdmin && (
                  <ServiceAssignments service={service} profiles={profiles} />
                )}
              </div>
            ))
          )}
          {isAdmin && profilesQuery.isError && (
            <p className="text-xs text-destructive">Could not load instructor profiles for assignment.</p>
          )}
        </CardContent>
      </Card>
      </div>


      <Card>
        <CardHeader>
          <CardTitle>3. Available Consultancy Services</CardTitle>
          <CardDescription>
            Browse all active Consultancy services. Services belonging to other instructors are visible here in read-only mode.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {catalogQuery.isLoading ? (
            <p className="text-sm text-muted-foreground">Loading service catalog...</p>
          ) : catalogQuery.isError ? (
            <p className="text-sm text-destructive">Could not load available services.</p>
          ) : catalog.length === 0 ? (
            <p className="text-sm text-muted-foreground">No active Consultancy services yet.</p>
          ) : (
            catalog.map((service) => (
              <div key={service.id} className="rounded-lg border p-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold">{service.name}</h3>
                    <p className="text-xs text-muted-foreground">
                      {service.category || 'General'} · /{service.slug}
                    </p>
                  </div>
                  <span className="rounded-full border px-2 py-1 text-xs">Active</span>
                </div>
                {service.description && (
                  <p className="mt-2 text-sm text-muted-foreground">{service.description}</p>
                )}
                <div className="mt-3 border-t pt-3">
                  <p className="mb-2 text-xs font-semibold text-muted-foreground">
                    Instructor(s)
                  </p>
                  {service.assigned_instructors?.length ? (
                    <div className="flex flex-wrap gap-2">
                      {service.assigned_instructors.map((instructor) => (
                        <div
                          key={instructor.profile_id}
                          className="rounded-md bg-muted px-3 py-2"
                        >
                          <p className="text-sm font-medium">{instructor.name}</p>
                          {instructor.professional_title && (
                            <p className="text-xs text-muted-foreground">
                              {instructor.professional_title}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-muted-foreground">Not assigned</p>
                  )}
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>

    </section>
  );
}
