import type { PublicInstructorProfile } from '@/lib/api';
import ConsultancyApplicationForm from './application-form';
import {
  listConsultancyProfiles,
  getConsultancyProfile,
} from '@/lib/api';

type PageProps = {
  searchParams: Promise<{
    consultant?: string;
    service?: string;
  }>;
};

export const dynamic = 'force-dynamic';

export default async function ConsultancyApplyPage({ searchParams }: PageProps) {
  const params = await searchParams;
  const consultantSlug = params.consultant?.trim() ?? '';
  const serviceSlug = params.service?.trim() ?? '';

  let profiles: PublicInstructorProfile[] = [];

  try {
    const result = await listConsultancyProfiles();
    profiles = result.items ?? [];
  } catch {
    profiles = [];
  }

  const normalizeLookup = (value: string) =>
    value.toLowerCase().normalize('NFKD').replace(/[\\u0300-\\u036f]/g, '').replace(/[^a-z0-9]/g, '');

  if (consultantSlug) {
    const matchedProfile = profiles.find((profile) =>
      normalizeLookup(profile.slug) === normalizeLookup(consultantSlug) ||
      normalizeLookup(profile.display_name) === normalizeLookup(consultantSlug)
    );

    try {
      const lookup = matchedProfile?.slug ?? consultantSlug;
      const selectedProfile = await getConsultancyProfile(lookup);

      if (selectedProfile) {
        profiles = [
          selectedProfile,
          ...profiles.filter((profile) => profile.uuid !== selectedProfile.uuid),
        ];
      }
    } catch {
      // Keep catalog profiles available if the detailed profile cannot be loaded.
    }
  }

  return (
    <ConsultancyApplicationForm
      profiles={profiles}
      initialConsultantSlug={consultantSlug}
      initialServiceSlug={serviceSlug}
    />
  );
}


