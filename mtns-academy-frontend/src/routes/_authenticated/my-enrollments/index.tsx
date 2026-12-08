import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { myEnrollmentsQueryOptions } from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';

export const Route = createFileRoute('/_authenticated/my-enrollments/')({
  loader: ({ context }) =>
    context.queryClient.ensureQueryData(myEnrollmentsQueryOptions()),
  component: MyEnrollmentsPage,
});

function openCourse(slug: string) {
  const publicWebUrl = (
    import.meta.env.VITE_PUBLIC_WEB_URL || 'http://localhost:3000'
  ).replace(/\/+$/, '');

  window.location.assign(
    `${publicWebUrl}/ncourse/${encodeURIComponent(slug)}`,
  );
}

function MyEnrollmentsPage() {
  const enrollmentsQuery = useQuery(myEnrollmentsQueryOptions());

  if (enrollmentsQuery.isLoading) {
    return (
      <div className="p-6 text-muted-foreground animate-pulse">
        Loading your courses...
      </div>
    );
  }

  if (enrollmentsQuery.isError) {
    return (
      <div className="p-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-destructive">
              Failed to load courses
            </CardTitle>
            <CardDescription>
              {getApiErrorMessage(enrollmentsQuery.error)}
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  const courses = (enrollmentsQuery.data?.items ?? []).filter(
    (enrollment) =>
      ['active', 'completed'].includes(enrollment.enrollment_status),
  );

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-5 sm:px-8 sm:py-6">
      <div>
        <h1 className="text-2xl font-bold">My Courses</h1>
        <p className="text-muted-foreground">
          Access your enrolled courses and continue learning.
        </p>
      </div>

      {courses.length === 0 ? (
        <Card>
          <CardContent className="py-8 text-center">
            <p className="font-medium">No enrolled courses yet.</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Your active courses will appear here after enrollment.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {courses.map((course) => (
            <Card key={course.uuid}>
              <CardHeader>
                <div className="flex items-start justify-between gap-3">
                  <div className="space-y-1">
                    <CardTitle className="text-base">
                      {course.course_name || course.course_slug || 'Course'}
                    </CardTitle>
                    <CardDescription>
                      Access your course lessons and learning resources.
                    </CardDescription>
                  </div>
                  <Badge
                    variant={
                      course.enrollment_status === 'completed'
                        ? 'outline'
                        : 'default'
                    }
                    className="capitalize"
                  >
                    {course.enrollment_status}
                  </Badge>
                </div>
              </CardHeader>

              <CardContent>
                <Button
                  className="w-full"
                  disabled={!course.course_slug}
                  onClick={() => {
                    if (course.course_slug) {
                      openCourse(course.course_slug);
                    }
                  }}
                >
                  Learning
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}