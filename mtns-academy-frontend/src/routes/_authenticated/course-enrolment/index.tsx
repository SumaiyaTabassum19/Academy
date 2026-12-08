import { createFileRoute, useRouter } from '@tanstack/react-router';
import { useSelfEnrollMutation } from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';

export const Route = createFileRoute('/_authenticated/course-enrolment/')({
  validateSearch: (search: Record<string, unknown>) => ({
    course_uuid:
      typeof search.course_uuid === 'string' ? search.course_uuid : '',
    course_slug:
      typeof search.course_slug === 'string' ? search.course_slug : '',
  }),
  component: CourseEnrolmentPage,
});

function CourseEnrolmentPage() {
  const { course_uuid, course_slug } = Route.useSearch();
  const router = useRouter();
  const enrolMutation = useSelfEnrollMutation();

  const validUuid =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
      course_uuid,
    );

  async function handleEnrol() {
    if (!validUuid) {
      toast.error('Invalid course information. Please return to the course page.');
      return;
    }

    try {
      await enrolMutation.mutateAsync(course_uuid);
      toast.success('Your enrollment request was submitted successfully!');
      await router.navigate({ to: '/my-enrollments' });
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  return (
    <div className="px-6 py-10 sm:px-8 max-w-3xl mx-auto">
      <Card>
        <CardHeader>
          <CardTitle className="text-2xl">Confirm Your Enrollment</CardTitle>
          <CardDescription>
            Review your course before submitting your enrollment request.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-6">
          {!validUuid ? (
            <div className="space-y-3">
              <p className="text-sm text-destructive">
                Course information is missing or invalid. Please return to the
                course page and try again.
              </p>
            </div>
          ) : (
            <>
              <div className="rounded-lg border p-4 space-y-2">
                <p className="text-sm text-muted-foreground">Selected course</p>
                <h2 className="text-lg font-semibold">
                  {course_slug
                    ? course_slug.replace(/-/g, ' ')
                    : 'Selected course'}
                </h2>
                <p className="text-xs text-muted-foreground break-all">
                  Course ID: {course_uuid}
                </p>
              </div>

              <div className="rounded-lg bg-muted p-4 space-y-2">
                <p className="text-sm font-medium">Before you continue</p>
                <p className="text-sm text-muted-foreground">
                  Submitting this request will create an enrollment under your
                  student account. Payment is not processed on this page.
                  Check your enrollment and payment status afterward in My
                  Enrollments.
                </p>
              </div>

              <Button
                className="w-full"
                onClick={handleEnrol}
                disabled={enrolMutation.isPending}
              >
                {enrolMutation.isPending
                  ? 'Submitting...'
                  : 'Confirm Enrolment'}
              </Button>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
