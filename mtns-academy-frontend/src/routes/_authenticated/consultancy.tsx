import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useEffect, useState, type ChangeEvent, type FormEvent } from 'react';
import { toast } from 'sonner';

import {
  consultancyProfilesQueryOptions,
  consultancyInstructorsQueryOptions,
  currentUserRolesQueryOptions,
  myConsultancyProfileQueryOptions,
  useCreateInstructorProfileMutation,
  useCreateMyConsultancyProfileMutation,
  useUpdateInstructorProfileMutation,
  useUpdateMyConsultancyProfileMutation,
  useDeleteInstructorProfileMutation,
  useDeleteMyConsultancyProfileMutation,
  useUploadConsultancyPhotoMutation,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { ConsultancyServiceManager } from '@/components/consultancy/consultancy-service-manager';
import { ConsultancyRequestManager } from '@/components/consultancy/consultancy-request-manager';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import type {
  InstructorProfile,
  InstructorCandidate,
} from '@/types/api';

export const Route = createFileRoute('/_authenticated/consultancy')({
  component: ConsultancyPage,
});

type ProfileForm = {
  user_uuid: string;
  slug: string;
  professional_title: string;
  bio: string;
  photo_url: string;
  years_experience: string;
  current_position: string;
  organization: string;
  specializations: string;
  countries: string;
  universities: string;
  languages: string;
  is_featured: boolean;
  is_published: boolean;
};

const emptyForm: ProfileForm = {
  user_uuid: '',
  slug: '',
  professional_title: '',
  bio: '',
  photo_url: '',
  years_experience: '0',
  current_position: '',
  organization: '',
  specializations: '',
  countries: '',
  universities: '',
  languages: '',
  is_featured: false,
  is_published: false,
};

function listValue(value: string) {
  return value.split(',').map((item) => item.trim()).filter(Boolean);
}

function profileToForm(profile: InstructorProfile): ProfileForm {
  return {
    user_uuid: profile.uuid ?? '',
    slug: profile.slug,
    professional_title: profile.professional_title,
    bio: profile.bio ?? '',
    photo_url: profile.photo_url ?? '',
    years_experience: String(profile.years_experience),
    current_position: profile.current_position ?? '',
    organization: profile.organization ?? '',
    specializations: profile.specializations.join(', '),
    countries: profile.countries.join(', '),
    universities: profile.universities.join(', '),
    languages: profile.languages.join(', '),
    is_featured: profile.is_featured,
    is_published: profile.is_published,
  };
}

function ConsultancyPage() {
  const { data: roleData, isLoading: rolesLoading } = useQuery(
    currentUserRolesQueryOptions,
  );
  const roles = roleData?.roles ?? [];
  const isAdmin = roles.includes('admin') || roles.includes('superadmin');
  const isInstructor = roles.includes('instructor');
  const isStudent = roles.includes('student');

  const profilesQuery = useQuery({
    ...consultancyProfilesQueryOptions(100),
    enabled: isAdmin,
  });
  const instructorsQuery = useQuery({
    ...consultancyInstructorsQueryOptions,
    enabled: isAdmin,
  });
  const ownProfileQuery = useQuery({
    ...myConsultancyProfileQueryOptions,
    enabled: isInstructor && !isAdmin,
  });

  const createMutation = useCreateInstructorProfileMutation();
  const createMyMutation = useCreateMyConsultancyProfileMutation();
  const updateMutation = useUpdateInstructorProfileMutation();
  const ownUpdateMutation = useUpdateMyConsultancyProfileMutation();
  const deleteMutation = useDeleteInstructorProfileMutation();
  const ownDeleteMutation = useDeleteMyConsultancyProfileMutation();
  const uploadPhotoMutation = useUploadConsultancyPhotoMutation();

  const [form, setForm] = useState<ProfileForm>(emptyForm);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [isEditingOwnProfile, setIsEditingOwnProfile] = useState(false);

  useEffect(() => {
    if (isInstructor && !isAdmin && ownProfileQuery.data) {
      setForm(profileToForm(ownProfileQuery.data));
    }
  }, [isInstructor, isAdmin, ownProfileQuery.data]);

  function updateField<K extends keyof ProfileForm>(
    key: K,
    value: ProfileForm[K],
  ) {
    setForm((previous) => ({ ...previous, [key]: value }));
  }

  async function handlePhotoChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;

    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp'];

    if (!allowedTypes.includes(file.type)) {
      toast.error('Only JPG, PNG or WebP images are allowed.');
      event.target.value = '';
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      toast.error('Image size must not exceed 5 MB.');
      event.target.value = '';
      return;
    }

    try {
      const photoUrl = await uploadPhotoMutation.mutateAsync(file);
      updateField('photo_url', photoUrl);
      toast.success('Photo uploaded. Save the profile to publish the change.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      event.target.value = '';
    }
  }

  function startEdit(profile: InstructorProfile) {
    setEditingId(profile.id);
    setForm(profileToForm(profile));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function resetForm() {
    setEditingId(null);
    setForm(emptyForm);
  }

  async function handleAdminSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const commonFields = {
      professional_title: form.professional_title.trim(),
      bio: form.bio.trim() || null,
      photo_url: form.photo_url.trim() || null,
      years_experience: Math.max(0, Number(form.years_experience) || 0),
      current_position: form.current_position.trim() || null,
      organization: form.organization.trim() || null,
      specializations: listValue(form.specializations),
      countries: listValue(form.countries),
      universities: listValue(form.universities),
      languages: listValue(form.languages),
    };

    try {
      if (editingId !== null) {
        await updateMutation.mutateAsync({
          profileId: editingId,
          data: {
            ...commonFields,
            slug: form.slug.trim(),
            is_featured: form.is_featured,
            is_published: form.is_published,
          },
        });
        toast.success('Consultancy profile updated.');
      } else {
        if (!form.user_uuid) {
          toast.error('Please select an instructor.');
          return;
        }
        await createMutation.mutateAsync({
          user_uuid: form.user_uuid,
          slug: form.slug.trim(),
          ...commonFields,
        });
        toast.success('Consultancy profile created.');
      }
      resetForm();
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function handleOwnSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const commonFields = {
      professional_title: form.professional_title.trim(),
      bio: form.bio.trim() || null,
      photo_url: form.photo_url.trim() || null,
      years_experience: Math.max(0, Number(form.years_experience) || 0),
      current_position: form.current_position.trim() || null,
      organization: form.organization.trim() || null,
      specializations: listValue(form.specializations),
      countries: listValue(form.countries),
      universities: listValue(form.universities),
      languages: listValue(form.languages),
    };

    try {
      if (ownProfile) {
        await ownUpdateMutation.mutateAsync(commonFields);
        toast.success('Your Consultancy profile has been updated.');
      } else {
        await createMyMutation.mutateAsync({
          slug: form.slug.trim(),
          ...commonFields,
        });
        toast.success('Your Consultancy profile has been created.');
      }
      await ownProfileQuery.refetch();
      setIsEditingOwnProfile(false);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function handleDelete(profile: InstructorProfile) {
    if (!window.confirm(`Delete the Consultancy profile for ${profile.display_name}?`)) {
      return;
    }
    try {
      await deleteMutation.mutateAsync(profile.id);
      if (editingId === profile.id) resetForm();
      toast.success('Consultancy profile deleted.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  if (rolesLoading) {
    return <p className="p-6 text-sm text-muted-foreground">Loading access...</p>;
  }

  if (!isAdmin && !isInstructor && !isStudent) {
    return (
      <Card>
        <CardContent className="p-6">
          You do not have permission to manage Consultancy profiles.
        </CardContent>
      </Card>
    );
  }

  const profiles = profilesQuery.data?.items ?? [];
  const instructors: InstructorCandidate[] = instructorsQuery.data ?? [];
  const ownProfile = ownProfileQuery.data;
  const ownProfileNotFound =
    ownProfileQuery.isError &&
    (ownProfileQuery.error as { response?: { status?: number } })
      ?.response?.status === 404;

  async function handleDeleteOwnProfile() {
    if (!ownProfile) return;
    if (!window.confirm("Delete your Consultancy profile? This will remove it from the public profile listing.")) {
      return;
    }
    try {
      await ownDeleteMutation.mutateAsync();
      await ownProfileQuery.refetch();
      setIsEditingOwnProfile(false);
      setForm(emptyForm);
      toast.success("Your Consultancy profile has been deleted.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  const fieldClass =
    'w-full rounded-md border border-input bg-background px-3 py-2 text-sm';
  const labelClass = 'mb-1 block text-sm font-medium';

  function renderProfileFields(adminMode: boolean) {
    return (
      <div className="grid gap-4 md:grid-cols-2">
        {adminMode && (
          <label>
            <span className={labelClass}>Instructor</span>
            <select
              className={fieldClass}
              value={form.user_uuid}
              disabled={editingId !== null}
              onChange={(event) => updateField('user_uuid', event.target.value)}
              required
            >
              <option value="">Select instructor</option>
              {instructors.map((instructor) => (
                <option key={instructor.uuid} value={instructor.uuid}>
                  {instructor.display_name} (@{instructor.username})
                </option>
              ))}
            </select>
          </label>
        )}

        {(adminMode || !ownProfile) && (
          <label>
            <span className={labelClass}>Profile slug</span>
            <input
              className={fieldClass}
              value={form.slug}
              onChange={(event) => updateField('slug', event.target.value)}
              placeholder="instructor-name"
              minLength={2}
              maxLength={180}
              required
            />
          </label>
        )}

        <label>
          <span className={labelClass}>Professional title</span>
          <input
            className={fieldClass}
            value={form.professional_title}
            onChange={(event) => updateField('professional_title', event.target.value)}
            minLength={2}
            maxLength={180}
            required
          />
        </label>
        <label>
          <span className={labelClass}>Years of experience</span>
          <input
            className={fieldClass}
            type="number"
            min="0"
            value={form.years_experience}
            onChange={(event) => updateField('years_experience', event.target.value)}
          />
        </label>
        <label>
          <span className={labelClass}>Current position</span>
          <input
            className={fieldClass}
            value={form.current_position}
            onChange={(event) => updateField('current_position', event.target.value)}
          />
        </label>
        <label>
          <span className={labelClass}>Organization</span>
          <input
            className={fieldClass}
            value={form.organization}
            onChange={(event) => updateField('organization', event.target.value)}
          />
        </label>
        <div className="space-y-2 md:col-span-2">
        <label htmlFor="consultancy-profile-photo" className={labelClass}>
          Profile photo
        </label>
        <input
          id="consultancy-profile-photo"
          className={fieldClass}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          disabled={uploadPhotoMutation.isPending}
          onChange={(event) => void handlePhotoChange(event)}
        />
        <p className="text-xs text-muted-foreground">
          JPG, PNG or WebP. Maximum 5 MB. Upload the photo, then save the profile.
        </p>
        {uploadPhotoMutation.isPending && (
          <p className="text-sm text-muted-foreground">Uploading profile photo...</p>
        )}
        {form.photo_url && (
          <div className="flex items-center gap-3">
            <img
              src={form.photo_url}
              alt="Profile photo preview"
              className="h-20 w-20 rounded-full border object-cover"
              onError={(event) => {
                event.currentTarget.style.display = 'none';
              }}
            />
            <span className="text-sm text-muted-foreground">
              Current / uploaded photo
            </span>
          </div>
        )}
      </div>
        <label>
          <span className={labelClass}>Specializations (comma separated)</span>
          <input
            className={fieldClass}
            value={form.specializations}
            onChange={(event) => updateField('specializations', event.target.value)}
            placeholder="Admissions, Visa Guidance"
          />
        </label>
        <label>
          <span className={labelClass}>Countries (comma separated)</span>
          <input
            className={fieldClass}
            value={form.countries}
            onChange={(event) => updateField('countries', event.target.value)}
            placeholder="UK, Canada, Australia"
          />
        </label>
        <label>
          <span className={labelClass}>Universities (comma separated)</span>
          <input
            className={fieldClass}
            value={form.universities}
            onChange={(event) => updateField('universities', event.target.value)}
          />
        </label>
        <label>
          <span className={labelClass}>Languages (comma separated)</span>
          <input
            className={fieldClass}
            value={form.languages}
            onChange={(event) => updateField('languages', event.target.value)}
            placeholder="Bangla, English"
          />
        </label>
        <label className="md:col-span-2">
          <span className={labelClass}>Biography</span>
          <textarea
            className={`${fieldClass} min-h-28`}
            value={form.bio}
            onChange={(event) => updateField('bio', event.target.value)}
          />
        </label>

        {adminMode && (
          <div className="flex flex-wrap gap-6 md:col-span-2">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={form.is_published}
                onChange={(event) => updateField('is_published', event.target.checked)}
              />
              Published
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={form.is_featured}
                onChange={(event) => updateField('is_featured', event.target.checked)}
              />
              Featured
            </label>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Consultancy</h1>
        <p className="text-muted-foreground">
          {isAdmin
            ? 'Create and manage instructor Consultancy profiles.'
            : 'View and update your Consultancy profile.'}
        </p>
      </div>


      {isAdmin && (
        <>
          <Card>
            <CardHeader>
              <CardTitle>{editingId === null ? 'Create instructor profile' : 'Edit instructor profile'}</CardTitle>
              <CardDescription>
                Manage the public Consultancy information for an instructor.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {instructorsQuery.isLoading ? (
                <p className="text-sm text-muted-foreground">Loading instructors...</p>
              ) : instructorsQuery.isError ? (
                <p className="text-sm text-destructive">Could not load instructor candidates.</p>
              ) : (
                <form onSubmit={handleAdminSubmit} className="space-y-4">
                  {renderProfileFields(true)}
                  <div className="flex flex-wrap gap-2">
                    <Button type="submit" disabled={createMutation.isPending || updateMutation.isPending}>
                      {editingId === null ? 'Create profile' : 'Save changes'}
                    </Button>
                    {editingId !== null && (
                      <Button type="button" variant="outline" onClick={resetForm}>
                        Cancel editing
                      </Button>
                    )}
                  </div>
                </form>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Instructor profiles</CardTitle>
              <CardDescription>
                Existing Consultancy profiles and their publication status.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {profilesQuery.isLoading ? (
                <p className="text-sm text-muted-foreground">Loading profiles...</p>
              ) : profilesQuery.isError ? (
                <p className="text-sm text-destructive">Could not load Consultancy profiles.</p>
              ) : profiles.length === 0 ? (
                <p className="text-sm text-muted-foreground">No Consultancy profiles have been created yet.</p>
              ) : (
                profiles.map((profile) => (
                  <div
                    key={profile.id}
                    className="flex flex-col justify-between gap-3 rounded-lg border p-4 md:flex-row md:items-center"
                  >
                    <div className="min-w-0">
                      <h3 className="font-semibold">{profile.display_name}</h3>
                      <p className="text-sm text-muted-foreground">{profile.professional_title}</p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        /{profile.slug} · {profile.years_experience} years experience
                      </p>
                      <div className="mt-2 flex flex-wrap gap-2 text-xs">
                        <span className="rounded-full border px-2 py-1">
                          {profile.is_published ? 'Published' : 'Unpublished'}
                        </span>
                        {profile.is_featured && (
                          <span className="rounded-full border px-2 py-1">Featured</span>
                        )}
                      </div>
                    </div>
                    <div className="flex shrink-0 gap-2">
                      <Button type="button" variant="outline" onClick={() => startEdit(profile)}>
                        Edit
                      </Button>
                      <Button
                        type="button"
                        variant="destructive"
                        disabled={deleteMutation.isPending}
                        onClick={() => void handleDelete(profile)}
                      >
                        Delete
                      </Button>
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </>
      )}

      {isInstructor && !isAdmin && (
        <Card>
          <CardHeader>
            <CardTitle>1. My Consultancy Profile</CardTitle>
            <CardDescription>
              Manage your public professional information.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {ownProfileQuery.isLoading ? (
              <p className="text-sm text-muted-foreground">Loading your profile...</p>
            ) : ownProfileQuery.isError && !ownProfileNotFound ? (
              <p className="text-sm text-destructive">
                Could not load your Consultancy profile. Please refresh and try again.
              </p>
            ) : ownProfile && !isEditingOwnProfile ? (
              <div className="space-y-4">
                <div className="rounded-lg border p-4">
                  <div className="flex flex-col gap-4 sm:flex-row">
                    {ownProfile.photo_url && (
                      <img
                        src={ownProfile.photo_url}
                        alt="Your Consultancy profile"
                        className="h-24 w-24 rounded-full border object-cover"
                      />
                    )}
                    <div className="min-w-0 flex-1 space-y-1 text-sm">
                      <p><strong>Profile URL slug:</strong> {ownProfile.slug}</p>
                      <p><strong>Professional title:</strong> {ownProfile.professional_title || "Not provided"}</p>
                      <p><strong>Current position:</strong> {ownProfile.current_position || "Not provided"}</p>
                      <p><strong>Organization:</strong> {ownProfile.organization || "Not provided"}</p>
                      <p><strong>Experience:</strong> {ownProfile.years_experience ?? 0} years</p>
                      <p>
                        <strong>Publication:</strong>{" "}
                        {ownProfile.is_published ? "Published" : "Not published"}
                      </p>
                    </div>
                  </div>
                  {ownProfile.bio && (
                    <div className="mt-4 border-t pt-3 text-sm">
                      <p className="mb-1 font-medium">Biography</p>
                      <p className="whitespace-pre-wrap text-muted-foreground">{ownProfile.bio}</p>
                    </div>
                  )}
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    onClick={() => {
                      setForm(profileToForm(ownProfile));
                      setIsEditingOwnProfile(true);
                    }}
                  >
                    Edit profile
                  </Button>
                  <Button
                    type="button"
                    variant="destructive"
                    disabled={ownDeleteMutation.isPending}
                    onClick={() => void handleDeleteOwnProfile()}
                  >
                    {ownDeleteMutation.isPending ? "Deleting..." : "Delete profile"}
                  </Button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleOwnSubmit} className="space-y-4">
                {ownProfile ? (
                  <div className="rounded-md border p-3 text-sm">
                    <p className="font-medium">Edit your Consultancy profile</p>
                    <p className="text-muted-foreground">
                      Update your information and save your changes.
                    </p>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">
                    Create your Consultancy profile. Your profile slug will be used in your public profile URL.
                  </p>
                )}

                {renderProfileFields(false)}

                <div className="flex flex-wrap gap-2">
                  <Button
                    type="submit"
                    disabled={ownUpdateMutation.isPending || createMyMutation.isPending}
                  >
                    {ownUpdateMutation.isPending || createMyMutation.isPending
                      ? "Saving..."
                      : ownProfile ? "Save changes" : "Create my profile"}
                  </Button>
                  {ownProfile && (
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => {
                        setForm(profileToForm(ownProfile));
                        setIsEditingOwnProfile(false);
                      }}
                    >
                      Cancel
                    </Button>
                  )}
                </div>
              </form>
            )}
          </CardContent>
        </Card>
      )}

      {(isAdmin || isInstructor) && (
        <ConsultancyServiceManager isAdmin={isAdmin} isInstructor={isInstructor} />
      )}

      <ConsultancyRequestManager
        isAdmin={isAdmin}
        isInstructor={isInstructor && !isAdmin}
        isStudent={isStudent && !isAdmin && !isInstructor}
      />


    </div>
  );
}
