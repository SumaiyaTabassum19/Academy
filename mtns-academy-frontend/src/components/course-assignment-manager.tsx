
import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import {
  courseAssignmentCandidatesQueryOptions,
  courseAssignmentsQueryOptions,
  useReplaceCourseAssignmentsMutation,
} from '@/lib/queries'
import type { CourseAssignmentUser } from '@/types/api'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Separator } from '@/components/ui/separator'

interface CourseAssignmentManagerProps {
  courseUuid: string
}

function getUserName(user: CourseAssignmentUser) {
  const fullName = [user.first_name, user.last_name]
    .filter(Boolean)
    .join(' ')

  return fullName || user.username
}

export function CourseAssignmentManager({
  courseUuid,
}: CourseAssignmentManagerProps) {
  const candidatesQuery = useQuery(courseAssignmentCandidatesQueryOptions)
  const assignmentsQuery = useQuery(
    courseAssignmentsQueryOptions(courseUuid),
  )
  const replaceMutation =
    useReplaceCourseAssignmentsMutation(courseUuid)

  const [instructorUuids, setInstructorUuids] = useState<string[]>([])
  const [teachingAssistantUuids, setTeachingAssistantUuids] =
    useState<string[]>([])

  useEffect(() => {
    if (assignmentsQuery.data) {
      setInstructorUuids(
        assignmentsQuery.data.instructors.map(user => user.uuid),
      )
      setTeachingAssistantUuids(
        assignmentsQuery.data.teaching_assistants.map(user => user.uuid),
      )
    }
  }, [assignmentsQuery.data])

  function handleSave() {
    replaceMutation.mutate({
      instructor_uuids: instructorUuids,
      teaching_assistant_uuids: teachingAssistantUuids,
    })
  }

  const isLoading =
    candidatesQuery.isLoading || assignmentsQuery.isLoading

  const hasError =
    candidatesQuery.isError || assignmentsQuery.isError

  return (
    <Card>
      <CardHeader>
        <CardTitle>Course Instructors & Teaching Assistants</CardTitle>
        <CardDescription>
          Assign multiple instructors and teaching assistants to this course.
          The same user can be assigned to multiple courses.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-6">
        {isLoading && (
          <p className="text-sm text-muted-foreground animate-pulse">
            Loading assignment information...
          </p>
        )}

        {hasError && (
          <Alert variant="destructive">
            <AlertTitle>Unable to load assignments</AlertTitle>
            <AlertDescription>
              Please refresh the page and try again.
            </AlertDescription>
          </Alert>
        )}

        {!isLoading && !hasError && candidatesQuery.data && (
          <>
            <section className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h3 className="font-semibold">Instructors</h3>
                  <p className="text-sm text-muted-foreground">
                    Select one or more instructors.
                  </p>
                </div>

                <Badge variant="secondary">
                  {instructorUuids.length} selected
                </Badge>
              </div>

              {candidatesQuery.data.instructors.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No active instructors found.
                </p>
              ) : (
                <div className="space-y-3 rounded-lg border p-4">
                  {candidatesQuery.data.instructors.map(user => (
                    <label
                      key={user.uuid}
                      className="flex cursor-pointer items-center gap-3"
                    >
                      <Checkbox
                        checked={instructorUuids.includes(user.uuid)}
                        onCheckedChange={checked => {
                          setInstructorUuids(current =>
                            checked === true
                              ? [...current, user.uuid]
                              : current.filter(id => id !== user.uuid),
                          )
                        }}
                      />

                      <span className="min-w-0 flex-1">
                        <span className="block text-sm font-medium">
                          {getUserName(user)}
                        </span>
                        <span className="block text-xs text-muted-foreground">
                          {user.email}
                        </span>
                      </span>

                      <Badge variant="outline">{user.status}</Badge>
                    </label>
                  ))}
                </div>
              )}
            </section>

            <Separator />

            <section className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h3 className="font-semibold">Teaching Assistants</h3>
                  <p className="text-sm text-muted-foreground">
                    Select one or more teaching assistants.
                  </p>
                </div>

                <Badge variant="secondary">
                  {teachingAssistantUuids.length} selected
                </Badge>
              </div>

              {candidatesQuery.data.teaching_assistants.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No active teaching assistants found.
                </p>
              ) : (
                <div className="space-y-3 rounded-lg border p-4">
                  {candidatesQuery.data.teaching_assistants.map(user => (
                    <label
                      key={user.uuid}
                      className="flex cursor-pointer items-center gap-3"
                    >
                      <Checkbox
                        checked={teachingAssistantUuids.includes(user.uuid)}
                        onCheckedChange={checked => {
                          setTeachingAssistantUuids(current =>
                            checked === true
                              ? [...current, user.uuid]
                              : current.filter(id => id !== user.uuid),
                          )
                        }}
                      />

                      <span className="min-w-0 flex-1">
                        <span className="block text-sm font-medium">
                          {getUserName(user)}
                        </span>
                        <span className="block text-xs text-muted-foreground">
                          {user.email}
                        </span>
                      </span>

                      <Badge variant="outline">{user.status}</Badge>
                    </label>
                  ))}
                </div>
              )}
            </section>

            {replaceMutation.isSuccess && (
              <Alert>
                <AlertTitle>Assignments updated</AlertTitle>
                <AlertDescription>
                  Course assignments have been saved successfully.
                </AlertDescription>
              </Alert>
            )}

            {replaceMutation.isError && (
              <Alert variant="destructive">
                <AlertTitle>Failed to save assignments</AlertTitle>
                <AlertDescription>
                  Please check your selection and try again.
                </AlertDescription>
              </Alert>
            )}

            <div className="flex justify-end">
              <Button
                onClick={handleSave}
                disabled={replaceMutation.isPending}
              >
                {replaceMutation.isPending
                  ? 'Saving...'
                  : 'Save Assignments'}
              </Button>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}
