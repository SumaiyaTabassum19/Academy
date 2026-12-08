
import { useState } from 'react';
import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';

import { getApiErrorMessage } from '@/lib/api';
import {
  enrollmentsQueryOptions,
  enrollmentPickerQueryOptions,
  useCancelEnrollmentMutation,
  useCreateEnrollmentMutation,
  useUpdateEnrollmentMutation,
} from '@/lib/queries';

import type {
  CourseEnrollment,
  EnrollmentStatus,
  EnrollmentPaymentStatus,
  PaymentType,
} from '@/types/api';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';

export const Route = createFileRoute('/_authenticated/enrollments/')({
  loader: ({ context }) =>
    context.queryClient.ensureQueryData(enrollmentsQueryOptions()),
  component: EnrollmentsPage,
});

const STATUS_VARIANT: Record<
  EnrollmentStatus,
  'default' | 'secondary' | 'destructive' | 'outline'
> = {
  active: 'default',
  pending: 'secondary',
  completed: 'outline',
  cancelled: 'destructive',
};

const PAYMENT_LABEL: Record<string, string> = {
  pending: 'Unpaid',
  paid: 'Paid',
  failed: 'Payment failed',
  refunded: 'Refunded',
};

const inputClass =
  'w-full rounded-md border border-input bg-background px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-ring';

function hasAccess(enrollment: CourseEnrollment) {
  if (enrollment.enrollment_status !== 'active') return false;
  if (enrollment.payment_type === 'free') return true;
  return enrollment.payment_status === 'paid';
}

function EnrollmentsPage() {
  const { data, isLoading, isError, error } = useQuery(
    enrollmentsQueryOptions(),
  );

  const { data: pickerData, isLoading: pickerLoading } = useQuery(
    enrollmentPickerQueryOptions(),
  );

  const createEnrollment = useCreateEnrollmentMutation();
  const updateEnrollment = useUpdateEnrollmentMutation();
  const cancel = useCancelEnrollmentMutation();

  const [createOpen, setCreateOpen] = useState(false);
  const [editTarget, setEditTarget] = useState<CourseEnrollment | null>(null);
  const [cancelTarget, setCancelTarget] =
    useState<CourseEnrollment | null>(null);

  const [courseId, setCourseId] = useState('');
  const [studentId, setStudentId] = useState('');
  const [paymentType, setPaymentType] = useState<PaymentType>('paid');
  const [promoCode, setPromoCode] = useState('');

  const [editEnrollmentStatus, setEditEnrollmentStatus] =
    useState<EnrollmentStatus>('pending');

  const [editPaymentStatus, setEditPaymentStatus] =
    useState<EnrollmentPaymentStatus>('pending');

  const enrollments = data?.items ?? [];

  function openCreateDialog() {
    setCourseId('');
    setStudentId('');
    setPaymentType('paid');
    setPromoCode('');
    setCreateOpen(true);
  }

  function openEditDialog(enrollment: CourseEnrollment) {
    setEditTarget(enrollment);
    setEditEnrollmentStatus(enrollment.enrollment_status);
    setEditPaymentStatus(enrollment.payment_status);
  }

  async function handleCreateEnrollment(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    if (!courseId || !studentId) {
      toast.error('Please select a course and a student.');
      return;
    }

    try {
      await createEnrollment.mutateAsync({
        course_id: Number(courseId),
        student_id: Number(studentId),
        payment_type: paymentType,
        ...(promoCode.trim() ? { promo_used: promoCode.trim() } : {}),
      });

      toast.success('Enrollment created successfully.');
      setCreateOpen(false);
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    }
  }

  async function handleUpdateEnrollment(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    if (!editTarget) return;

    try {
      await updateEnrollment.mutateAsync({
        uuid: editTarget.uuid,
        data: {
          enrollment_status: editEnrollmentStatus,
          payment_status: editPaymentStatus,
        },
      });

      toast.success('Enrollment updated successfully.');
      setEditTarget(null);
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    }
  }

  async function confirmCancel() {
    if (!cancelTarget) return;

    try {
      await cancel.mutateAsync(cancelTarget.uuid);
      toast.success(
        'Enrollment cancelled. Course access is revoked immediately.',
      );
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    } finally {
      setCancelTarget(null);
    }
  }

  function getCourseName(id: number) {
    return (
      pickerData?.courses.find(course => course.id === id)?.name ??
      `Course #${id}`
    );
  }

  function getStudentName(id: number) {
    const student = pickerData?.students.find(
      item => item.id === id,
    );

    return student
      ? `${student.display_name} (${student.email})`
      : `Student #${id}`;
  }

  if (isLoading) {
    return (
      <div className="p-6 text-muted-foreground animate-pulse">
        Loading enrolments…
      </div>
    );
  }

  if (isError) {
    return (
      <div className="p-6">
        <Card className="max-w-md text-center">
          <CardHeader>
            <CardTitle className="text-destructive">
              Failed to load enrolments
            </CardTitle>
            <CardDescription>
              {getApiErrorMessage(error)}
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Page heading */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Enrolments</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Manage student course enrolments, payment status and access.
          </p>
          <p className="text-sm text-muted-foreground mt-1">
            {data?.total ?? 0} enrolment
            {data?.total === 1 ? '' : 's'} found.
          </p>
        </div>

        <Button onClick={openCreateDialog}>
          + Create Enrollment
        </Button>
      </div>

      {/* Enrollment list */}
      <div className="space-y-3">
        {enrollments.map(enrollment => (
          <Card key={enrollment.uuid}>
            <CardContent className="flex flex-wrap items-center gap-4 py-4">
              <div className="flex-1 min-w-64 space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">
                    {getCourseName(enrollment.course_id)}
                  </span>

                  <Badge
                    variant={
                      STATUS_VARIANT[enrollment.enrollment_status]
                    }
                  >
                    {enrollment.enrollment_status}
                  </Badge>

                  <Badge variant="outline">
                    {PAYMENT_LABEL[enrollment.payment_status] ??
                      enrollment.payment_status}
                  </Badge>

                  <Badge variant="secondary">
                    {enrollment.payment_type}
                  </Badge>

                  {hasAccess(enrollment) && (
                    <Badge variant="secondary">
                      Can watch
                    </Badge>
                  )}
                </div>

                <p className="text-sm text-muted-foreground">
                  {getStudentName(enrollment.student_id)}
                </p>

                <p className="text-sm text-muted-foreground">
                  {enrollment.total_amount
                    ? `Amount: ${enrollment.total_amount} ${enrollment.currency ?? ''}`
                    : 'Free enrollment'}
                  {enrollment.created_at
                    ? ` · Created: ${new Date(enrollment.created_at).toLocaleDateString()}`
                    : ''}
                </p>
              </div>

              <div className="flex flex-wrap gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => openEditDialog(enrollment)}
                  disabled={
                    enrollment.enrollment_status === 'cancelled'
                  }
                >
                  Update Status
                </Button>

                <Button
                  variant="destructive"
                  size="sm"
                  onClick={() => setCancelTarget(enrollment)}
                  disabled={
                    enrollment.enrollment_status === 'cancelled'
                  }
                >
                  Cancel
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}

        {enrollments.length === 0 && (
          <Card>
            <CardContent className="py-10 text-center text-sm text-muted-foreground">
              No enrolments yet. Create an enrollment to get started.
            </CardContent>
          </Card>
        )}
      </div>

      {/* Create Enrollment Dialog */}
      <Dialog
        open={createOpen}
        onOpenChange={setCreateOpen}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create Enrollment</DialogTitle>
            <DialogDescription>
              Select a course and student to create a new enrollment.
            </DialogDescription>
          </DialogHeader>

          {pickerLoading ? (
            <p className="py-4 text-sm text-muted-foreground">
              Loading courses and students…
            </p>
          ) : (
            <form
              onSubmit={handleCreateEnrollment}
              className="space-y-4"
            >
              <div className="space-y-2">
                <label className="text-sm font-medium">
                  Course
                </label>

                <select
                  className={inputClass}
                  value={courseId}
                  onChange={event =>
                    setCourseId(event.target.value)
                  }
                  required
                >
                  <option value="">Select a course</option>

                  {pickerData?.courses.map(course => (
                    <option
                      key={course.id}
                      value={course.id}
                    >
                      {course.name} ({course.status})
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium">
                  Student
                </label>

                <select
                  className={inputClass}
                  value={studentId}
                  onChange={event =>
                    setStudentId(event.target.value)
                  }
                  required
                >
                  <option value="">Select a student</option>

                  {pickerData?.students.map(student => (
                    <option
                      key={student.id}
                      value={student.id}
                    >
                      {student.display_name} — {student.email}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium">
                  Payment Type
                </label>

                <select
                  className={inputClass}
                  value={paymentType}
                  onChange={event =>
                    setPaymentType(event.target.value as PaymentType)
                  }
                >
                  <option value="paid">Paid</option>
                  <option value="free">Free</option>
                  <option value="partial">Partial</option>
                </select>
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium">
                  Promo Code (Optional)
                </label>

                <input
                  className={inputClass}
                  value={promoCode}
                  onChange={event =>
                    setPromoCode(event.target.value)
                  }
                  placeholder="Enter promo code"
                />
              </div>

              <DialogFooter>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setCreateOpen(false)}
                >
                  Cancel
                </Button>

                <Button
                  type="submit"
                  disabled={
                    createEnrollment.isPending ||
                    !pickerData?.courses.length ||
                    !pickerData?.students.length
                  }
                >
                  {createEnrollment.isPending
                    ? 'Creating…'
                    : 'Create Enrollment'}
                </Button>
              </DialogFooter>
            </form>
          )}

          {!pickerLoading &&
            (!pickerData?.courses.length ||
              !pickerData?.students.length) && (
              <p className="text-sm text-muted-foreground">
                No available courses or active students were found.
              </p>
            )}
        </DialogContent>
      </Dialog>

      {/* Update Enrollment Dialog */}
      <Dialog
        open={editTarget !== null}
        onOpenChange={open => !open && setEditTarget(null)}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Update Enrollment</DialogTitle>
            <DialogDescription>
              Update the enrollment and payment status.
              {editTarget && (
                <span className="block mt-2">
                  {getCourseName(editTarget.course_id)}
                </span>
              )}
            </DialogDescription>
          </DialogHeader>

          <form
            onSubmit={handleUpdateEnrollment}
            className="space-y-4"
          >
            <div className="space-y-2">
              <label className="text-sm font-medium">
                Enrollment Status
              </label>

              <select
                className={inputClass}
                value={editEnrollmentStatus}
                onChange={event =>
                  setEditEnrollmentStatus(
                    event.target.value as EnrollmentStatus,
                  )
                }
              >
                <option value="pending">Pending</option>
                <option value="active">Active</option>
                <option value="completed">Completed</option>
              </select>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">
                Payment Status
              </label>

              <select
                className={inputClass}
                value={editPaymentStatus}
                onChange={event =>
                  setEditPaymentStatus(
                    event.target.value as EnrollmentPaymentStatus,
                  )
                }
              >
                <option value="pending">Pending / Unpaid</option>
                <option value="paid">Paid</option>
                <option value="failed">Failed</option>
              </select>
            </div>

            <p className="text-xs text-muted-foreground">
              Marking a payment as Paid here is an administrative
              status update; it does not create a payment transaction.
              Actual refunds should be processed from the Payments page.
            </p>

            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => setEditTarget(null)}
              >
                Close
              </Button>

              <Button
                type="submit"
                disabled={updateEnrollment.isPending}
              >
                {updateEnrollment.isPending
                  ? 'Saving…'
                  : 'Save Changes'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Cancel Enrollment Confirmation */}
      <Dialog
        open={cancelTarget !== null}
        onOpenChange={open => !open && setCancelTarget(null)}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              Cancel this enrolment?
            </DialogTitle>

            <DialogDescription>
              The learner loses course access immediately.
              This does not refund their payment. Process an actual
              refund separately from the Payments screen.
            </DialogDescription>
          </DialogHeader>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setCancelTarget(null)}
            >
              Keep it
            </Button>

            <Button
              variant="destructive"
              onClick={confirmCancel}
              disabled={cancel.isPending}
            >
              {cancel.isPending
                ? 'Cancelling…'
                : 'Cancel enrolment'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
