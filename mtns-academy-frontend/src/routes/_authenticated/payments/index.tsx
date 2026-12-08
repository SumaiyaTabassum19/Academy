import { useState } from 'react';
import { createFileRoute } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';

import { getApiErrorMessage } from '@/lib/api';
import {
  currentUserRolesQueryOptions,
  myPaymentsQueryOptions,
  consultancyMyRequestsQueryOptions,
  myEnrollmentsQueryOptions,
  paymentsQueryOptions,
  useInitiatePaymentMutation,
  useReconcilePaymentsMutation,
  useRefundPaymentMutation,
} from '@/lib/queries';
import type { CourseEnrollment, Payment, PaymentStatus } from '@/types/api';
import type { ConsultancyRequest } from '@/lib/queries';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

export const Route = createFileRoute('/_authenticated/payments/')({
  component: PaymentsPage,
});

const STATUS_VARIANT: Record<PaymentStatus, 'default' | 'secondary' | 'destructive' | 'outline'> = {
  succeeded: 'default',
  pending: 'secondary',
  initiated: 'secondary',
  failed: 'destructive',
  cancelled: 'outline',
  expired: 'outline',
  refunded: 'destructive',
  partially_refunded: 'secondary',
};

const STATUS_LABEL: Record<PaymentStatus, string> = {
  succeeded: 'Succeeded',
  pending: 'Pending',
  initiated: 'Initiated',
  failed: 'Failed',
  cancelled: 'Cancelled',
  expired: 'Expired',
  refunded: 'Refunded',
  partially_refunded: 'Partly refunded',
};

/** Only a settled payment can be returned. Anything already fully refunded, or
 *  that never succeeded, has nothing to give back. */
function isRefundable(payment: Payment) {
  return payment.status === 'succeeded' || payment.status === 'partially_refunded';
}

function PaymentsPage() {
  const { data: roleData, isLoading } = useQuery(currentUserRolesQueryOptions);

  if (isLoading) {
    return <div className="p-6 text-muted-foreground animate-pulse">Loading access...</div>;
  }

  const roles = roleData?.roles ?? [];
  const isStudent =
    roles.includes('student') &&
    !roles.includes('admin') &&
    !roles.includes('superadmin') &&
    !roles.includes('instructor');

  return isStudent ? <StudentPaymentsPage /> : <AdminPaymentsPage />;
}

type StudentFreeService = {
  service_type: 'it_service' | 'rd_service';
  uuid: string;
  service_slug: string;
  project_title?: string | null;
  status: string;
  total_amount: string | number;
  currency: string;
  created_at?: string | null;
};

function StudentPaymentsPage() {
  const paymentsQuery = useQuery(myPaymentsQueryOptions());
  const enrollmentsQuery = useQuery(myEnrollmentsQueryOptions());
  const consultancyQuery = useQuery(consultancyMyRequestsQueryOptions);
  const initiatePayment = useInitiatePaymentMutation();

  const payments = paymentsQuery.data?.items ?? [];
  const enrollments = enrollmentsQuery.data?.items ?? [];
  const consultancyRequests = consultancyQuery.data ?? [];
  const freeServices = (
    paymentsQuery.data as
      | (typeof paymentsQuery.data & { free_services?: StudentFreeService[] })
      | undefined
  )?.free_services ?? [];

  const freeCourseEnrollments = enrollments.filter(enrollment =>
    enrollment.payment_type === 'free' &&
    enrollment.payment_status === 'paid' &&
    (enrollment.enrollment_status === 'active' ||
      enrollment.enrollment_status === 'completed')
  );


  const payableConsultancyRequests = consultancyRequests.filter(request =>
    request.payment_type === 'paid' &&
    request.status === 'awaiting_payment' &&
    ['unpaid', 'failed'].includes(request.payment_status) &&
    Number(request.approved_amount ?? 0) > 0
  );

  const unpaidEnrollments = enrollments.filter(enrollment =>
    enrollment.payment_type !== 'free' &&
    enrollment.payment_status !== 'paid' &&
    enrollment.payment_status !== 'refunded'
  );

  async function payConsultancy(request: ConsultancyRequest) {
    try {
      const result = await initiatePayment.mutateAsync({
        consultancy_request_uuid: request.uuid,
        idempotency_key: crypto.randomUUID(),
      });

      if (!result.redirect_url) {
        throw new Error('Payment gateway did not return a redirect URL.');
      }

      window.location.assign(result.redirect_url);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function payEnrollment(enrollment: CourseEnrollment) {
    try {
      const result = await initiatePayment.mutateAsync({
        enrollment_uuid: enrollment.uuid,
        idempotency_key: crypto.randomUUID(),
      });

      window.location.assign(result.redirect_url);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  if (paymentsQuery.isLoading || enrollmentsQuery.isLoading || consultancyQuery.isLoading) {
    return <div className="p-6 text-muted-foreground animate-pulse">Loading your payments...</div>;
  }

  if (paymentsQuery.isError || enrollmentsQuery.isError || consultancyQuery.isError) {
    return (
      <div className="p-6">
        <Card className="max-w-md">
          <CardHeader>
            <CardTitle className="text-destructive">Failed to load your payments</CardTitle>
            <CardDescription>
              {getApiErrorMessage(paymentsQuery.error ?? enrollmentsQuery.error ?? consultancyQuery.error)}
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">My Payments</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Your course and service payment history
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Unpaid Course Enrollments</CardTitle>
          <CardDescription>Complete payment to access your paid courses.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {unpaidEnrollments.length === 0 && (
            <p className="text-sm text-muted-foreground">No unpaid course enrollments.</p>
          )}

          {unpaidEnrollments.map(enrollment => (
            <div
              key={enrollment.uuid}
              className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-4"
            >
              <div className="min-w-0 flex-1">
                <p className="font-medium">
                  {enrollment.course_name || `Course #${enrollment.course_id}`}
                </p>
                <p className="text-xs text-muted-foreground">
                  {enrollment.payment_status} Â· {enrollment.enrollment_status}
                </p>
                <p className="text-sm font-semibold mt-1">
                  {enrollment.total_amount ?? 'â€”'} {enrollment.currency ?? ''}
                </p>
              </div>

              <Button
                disabled={initiatePayment.isPending}
                onClick={() => payEnrollment(enrollment)}
              >
                Pay Now
              </Button>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Enrollments & Services</CardTitle>
          <CardDescription>Your courses and services.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {freeCourseEnrollments.map(enrollment => (
            <div key={`course-${enrollment.uuid}`} className="flex items-center justify-between gap-3 rounded-lg border p-4">
              <p className="font-medium">
                {enrollment.course_name || `Course #${enrollment.course_id}`}
              </p>
              <Badge variant="secondary">Paid</Badge>
            </div>
          ))}

          {freeServices.map(service => (
            <div key={`${service.service_type}-${service.uuid}`} className="flex items-center justify-between gap-3 rounded-lg border p-4">
              <div className="min-w-0">
                <p className="font-medium">
                  {service.project_title || service.service_slug}
                </p>
                <p className="text-xs text-muted-foreground">
                  {service.service_type === 'it_service' ? 'IT Services' : 'R&D Services'}
                </p>
              </div>
              <Badge variant="secondary">Paid</Badge>
            </div>
          ))}

          {freeCourseEnrollments.length === 0 && freeServices.length === 0 && (
            <p className="text-sm text-muted-foreground">
              No enrollments or services found.
            </p>
          )}
        </CardContent>
      </Card>

      <div>
      <Card>
        <CardHeader>
          <CardTitle>Consultancy Payments</CardTitle>
          <CardDescription>Approved consultancy requests awaiting payment.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {payableConsultancyRequests.length === 0 && (
            <p className="text-sm text-muted-foreground">
              No consultancy payments due.
            </p>
          )}

          {payableConsultancyRequests.map(request => (
            <div
              key={request.uuid}
              className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-4"
            >
              <div className="min-w-0 flex-1">
                <p className="font-medium">
                  {request.service_name || 'Consultancy Service'}
                </p>
                <p className="text-sm text-muted-foreground">{request.subject}</p>
                <p className="text-xs text-muted-foreground mt-1">
                  Approved amount Â· {request.approved_amount} {request.currency}
                </p>
                <Badge variant="secondary" className="mt-2">
                  {request.payment_status}
                </Badge>
              </div>

              <Button
                disabled={initiatePayment.isPending}
                onClick={() => payConsultancy(request)}
              >
                Pay Now
              </Button>
            </div>
          ))}
        </CardContent>
      </Card>

        <h2 className="text-lg font-semibold mb-3">Payment History</h2>
        <div className="space-y-3">
          {payments.map(payment => (
            <Card key={payment.uuid}>
              <CardContent className="flex flex-wrap items-center justify-between gap-3 py-4">
                <div className="min-w-0 flex-1">
                  <p className="font-semibold">
                    {payment.payment_target === 'it_service'
                      ? 'IT Services'
                      : payment.payment_target === 'rd_service'
                        ? 'R&D Services'
                        : payment.payment_target === 'consultancy'
                          ? 'Consultancy'
                          : payment.payment_target === 'counseling'
                            ? 'Counseling'
                            : payment.course_name || 'Course'}
                  </p>
                  {payment.payment_target === 'it_service' && (
                    <p className="text-sm text-muted-foreground">
                      {payment.it_service_project_title || payment.it_service_service_slug || 'IT Service'}
                      {payment.it_service_payment_stage && ` Â· ${payment.it_service_payment_stage} payment`}
                    </p>
                  )}
                  {payment.payment_target === 'rd_service' && (
                    <p className="text-sm text-muted-foreground">
                      {payment.rd_service_project_title || payment.rd_service_service_slug || 'R&D Service'}
                      {payment.rd_service_payment_stage && ` Â· ${payment.rd_service_payment_stage} payment`}
                    </p>
                  )}
                  {payment.payment_target === 'consultancy' && (
                    <p className="text-sm text-muted-foreground">
                      {payment.consultancy_subject || 'Consultancy request'}
                    </p>
                  )}
                  {payment.payment_target === 'counseling' && payment.counseling_package_name && (
                    <p className="text-sm text-muted-foreground">
                      {payment.counseling_package_name}
                    </p>
                  )}
                  <p className="text-xs text-muted-foreground break-all">
                    {payment.merchant_ref}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {payment.created_at ?? ''}
                  </p>
                </div>
                <div className="text-right">
                  <p className="font-semibold tabular-nums">
                    {payment.amount} {payment.currency}
                  </p>
                  <Badge variant={STATUS_VARIANT[payment.status]}>
                    {STATUS_LABEL[payment.status]}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          ))}

          {payments.length === 0 && (
            <p className="text-sm text-muted-foreground py-6 text-center">
              No payment history found.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

function AdminPaymentsPage() {
  const [status, setStatus] = useState<PaymentStatus | undefined>(undefined);
  const { data, isLoading, isError, error } = useQuery(paymentsQueryOptions(status));
  const refund = useRefundPaymentMutation();
  const reconcile = useReconcilePaymentsMutation();

  const [target, setTarget] = useState<Payment | null>(null);
  const [detailsTarget, setDetailsTarget] = useState<Payment | null>(null);
  const [amount, setAmount] = useState('');
  const [reason, setReason] = useState('');
  const [dialogError, setDialogError] = useState('');

  const payments = data?.items ?? [];
  const unsettled = payments.filter(p => p.status === 'initiated' || p.status === 'pending').length;

  function openRefund(payment: Payment) {
    setTarget(payment);
    setAmount(payment.amount);
    setReason('');
    setDialogError('');
  }

  async function submitRefund() {
    if (!target) return;
    try {
      const result = await refund.mutateAsync({ uuid: target.uuid, amount, reason });
      toast.success(
        result.payment_status === 'refunded'
          ? 'Refunded in full. The enrolment has been cancelled.'
          : `Refunded ${result.amount}. The enrolment stays active.`,
      );
      setTarget(null);
    } catch (e) {
      setDialogError(getApiErrorMessage(e));
    }
  }

  async function runReconcile() {
    try {
      const result = await reconcile.mutateAsync();
      toast.success(
        result.examined === 0
          ? 'Nothing was stuck.'
          : `Examined ${result.examined}, settled ${result.settled}, still unsettled ${result.still_unsettled}.`,
      );
    } catch (e) {
      toast.error(getApiErrorMessage(e));
    }
  }

  if (isLoading) {
    return <div className="p-6 text-muted-foreground animate-pulse">Loading paymentsÃ¢â‚¬Â¦</div>;
  }

  if (isError) {
    return (
      <div className="p-6">
        <Card className="max-w-md text-center">
          <CardHeader>
            <CardTitle className="text-destructive">Failed to load payments</CardTitle>
            <CardDescription>{getApiErrorMessage(error)}</CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Payments</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {data?.total ?? 0} payment{data?.total === 1 ? '' : 's'}
            {unsettled > 0 && ` Ã‚Â· ${unsettled} still unsettled`}
          </p>
        </div>
        <Button variant="outline" onClick={runReconcile} disabled={reconcile.isPending}>
          {reconcile.isPending ? 'ReconcilingÃ¢â‚¬Â¦' : 'Reconcile stuck payments'}
        </Button>
      </div>

      {unsettled > 0 && (
        <Card className="border-accent/60 bg-accent/10">
          <CardContent className="py-3 text-sm">
            {unsettled} payment{unsettled === 1 ? ' is' : 's are'} still awaiting a gateway result.
            Gateway notifications are not always delivered Ã¢â‚¬â€ reconciling asks the gateway directly.
          </CardContent>
        </Card>
      )}

      <Select
        value={status ?? 'all'}
        onValueChange={v => setStatus(v === 'all' ? undefined : (v as PaymentStatus))}
      >
        <SelectTrigger className="w-56">
          <SelectValue placeholder="All statuses" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All statuses</SelectItem>
          {(Object.keys(STATUS_LABEL) as PaymentStatus[]).map(s => (
            <SelectItem key={s} value={s}>
              {STATUS_LABEL[s]}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <div className="space-y-2">
        {payments.map(payment => (
          <Card key={payment.uuid}>
            <CardContent className="flex flex-wrap items-center gap-4 py-4">
              <div className="flex-1 min-w-56">
                <div className="flex items-center gap-2">
                  <span className="font-medium tabular-nums">
                    {payment.amount} {payment.currency}
                  </span>
                  <Badge variant={STATUS_VARIANT[payment.status]}>{STATUS_LABEL[payment.status]}</Badge>
                  <Badge variant="outline">{payment.provider}</Badge>
                  <Badge variant={payment.payment_target === 'it_service' ? 'secondary' : 'outline'}>
                    {payment.payment_target === 'it_service'
                      ? 'IT Services'
                      : payment.payment_target === 'counseling'
                        ? 'Counseling'
                        : 'Course'}
                  </Badge>
                  {payment.it_service_payment_stage && (
                    <Badge variant="outline">
                      {payment.it_service_payment_stage === 'advance' ? 'Advance' : 'Final'}
                    </Badge>
                  )}
                </div>
                {payment.payment_target === 'it_service' && (
                  <div className="mt-1 text-sm">
                    <p className="font-medium">
                      {payment.it_service_customer_name || 'Guest customer'}
                      {payment.it_service_project_title && ` Ã¢â‚¬â€ ${payment.it_service_project_title}`}
                    </p>
                    {payment.it_service_customer_email && (
                      <p className="text-muted-foreground">{payment.it_service_customer_email}</p>
                    )}
                    {payment.it_service_service_slug && (
                      <p className="text-muted-foreground">
                        Service: {payment.it_service_service_slug.replaceAll('-', ' ')}
                      </p>
                    )}
                  </div>
                )}
                <p className="text-sm text-muted-foreground truncate mt-0.5">
                  {payment.merchant_ref}
                  {payment.gateway_transaction_id && ` Ã‚Â· ${payment.gateway_transaction_id}`}
                </p>
                {payment.failure_reason && (
                  <p className="text-sm text-destructive mt-0.5">{payment.failure_reason}</p>
                )}
              </div>

              <Button
                variant="outline"
                size="sm"
                onClick={() => setDetailsTarget(payment)}
              >
                View Details
              </Button>

              {payment.payment_target !== 'it_service' && (
                <Button
                  variant="destructive"
                  size="sm"
                  disabled={!isRefundable(payment)}
                  title={isRefundable(payment) ? undefined : 'Only a settled payment can be refunded'}
                  onClick={() => openRefund(payment)}
                >
                  Refund
                </Button>
              )}
            </CardContent>
          </Card>
        ))}

        {payments.length === 0 && (
          <p className="text-sm text-muted-foreground py-8 text-center">No payments match that filter.</p>
        )}
      </div>

      <Dialog
        open={detailsTarget !== null}
        onOpenChange={open => !open && setDetailsTarget(null)}
      >
        <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Payment Details</DialogTitle>
            <DialogDescription>
              Complete transaction information and payment reference.
            </DialogDescription>
          </DialogHeader>

          {detailsTarget && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="outline">
                  {detailsTarget.payment_target === 'it_service'
                    ? 'IT Services'
                    : detailsTarget.payment_target === 'counseling'
                      ? 'Counseling'
                      : 'Course'}
                </Badge>
                <Badge variant={STATUS_VARIANT[detailsTarget.status]}>
                  {STATUS_LABEL[detailsTarget.status]}
                </Badge>
                {detailsTarget.it_service_payment_stage && (
                  <Badge variant="secondary">
                    {detailsTarget.it_service_payment_stage === 'advance'
                      ? 'Advance Payment'
                      : 'Final Payment'}
                  </Badge>
                )}
              </div>

              <div className="rounded-lg border p-4">
                <p className="text-sm text-muted-foreground">Payment Amount</p>
                <p className="text-2xl font-semibold tabular-nums">
                  {detailsTarget.amount} {detailsTarget.currency}
                </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <p className="text-xs text-muted-foreground">Payment UUID</p>
                  <p className="text-sm font-medium break-all">{detailsTarget.uuid}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Provider</p>
                  <p className="text-sm font-medium">{detailsTarget.provider}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Merchant Reference</p>
                  <p className="text-sm font-medium break-all">{detailsTarget.merchant_ref}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Gateway Transaction ID</p>
                  <p className="text-sm font-medium break-all">
                    {detailsTarget.gateway_transaction_id || '?'}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Gateway Status</p>
                  <p className="text-sm font-medium">{detailsTarget.gateway_status || '?'}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Failure Code</p>
                  <p className="text-sm font-medium">{detailsTarget.failure_code || '?'}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Created At</p>
                  <p className="text-sm font-medium">{detailsTarget.created_at || '?'}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Paid At</p>
                  <p className="text-sm font-medium">{detailsTarget.paid_at || '?'}</p>
                </div>
              </div>

              {detailsTarget.payment_target === 'it_service' && (
                <div className="space-y-3 rounded-lg border p-4">
                  <h3 className="font-semibold">IT Services Information</h3>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <p className="text-xs text-muted-foreground">Customer</p>
                      <p className="text-sm font-medium">
                        {detailsTarget.it_service_customer_name || 'Guest customer'}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Customer Email</p>
                      <p className="text-sm font-medium break-all">
                        {detailsTarget.it_service_customer_email || '?'}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Project</p>
                      <p className="text-sm font-medium">
                        {detailsTarget.it_service_project_title || '?'}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Service</p>
                      <p className="text-sm font-medium">
                        {detailsTarget.it_service_service_slug?.replaceAll('-', ' ') || '?'}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Request UUID</p>
                      <p className="text-sm font-medium break-all">
                        {detailsTarget.it_service_request_uuid || '?'}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Payment Stage</p>
                      <p className="text-sm font-medium">
                        {detailsTarget.it_service_payment_stage
                          ? detailsTarget.it_service_payment_stage === 'advance'
                            ? 'Advance'
                            : 'Final'
                          : '?'}
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {detailsTarget.payment_target === 'course' && (
                <div className="space-y-3 rounded-lg border p-4">
                  <h3 className="font-semibold">Course Enrollment Information</h3>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <p className="text-xs text-muted-foreground">Student</p>
                      <p className="text-sm font-medium">{detailsTarget.course_student_name || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Student Email</p>
                      <p className="text-sm font-medium break-all">{detailsTarget.course_student_email || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Course</p>
                      <p className="text-sm font-medium">{detailsTarget.course_name || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Course Slug</p>
                      <p className="text-sm font-medium">{detailsTarget.course_slug || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Enrollment Status</p>
                      <p className="text-sm font-medium">{detailsTarget.course_enrollment_status || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Enrollment Payment Status</p>
                      <p className="text-sm font-medium">{detailsTarget.course_payment_status || '?'}</p>
                    </div>
                    <div className="sm:col-span-2">
                      <p className="text-xs text-muted-foreground">Enrollment UUID</p>
                      <p className="text-sm font-medium break-all">{detailsTarget.course_enrollment_uuid || '?'}</p>
                    </div>
                  </div>
                </div>
              )}

              {detailsTarget.payment_target === 'counseling' && (
                <div className="space-y-3 rounded-lg border p-4">
                  <h3 className="font-semibold">Counseling Booking Information</h3>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <p className="text-xs text-muted-foreground">Student</p>
                      <p className="text-sm font-medium">{detailsTarget.counseling_student_name || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Student Email</p>
                      <p className="text-sm font-medium break-all">{detailsTarget.counseling_student_email || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Package</p>
                      <p className="text-sm font-medium">{detailsTarget.counseling_package_name || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Duration</p>
                      <p className="text-sm font-medium">
                        {detailsTarget.counseling_duration_minutes
                          ? `${detailsTarget.counseling_duration_minutes} minutes`
                          : '?'}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Session Mode</p>
                      <p className="text-sm font-medium">{detailsTarget.counseling_session_mode || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Payment Flow</p>
                      <p className="text-sm font-medium">{detailsTarget.counseling_payment_flow || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Booking Status</p>
                      <p className="text-sm font-medium">{detailsTarget.counseling_booking_status || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Booking Payment Status</p>
                      <p className="text-sm font-medium">{detailsTarget.counseling_booking_payment_status || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Session Start</p>
                      <p className="text-sm font-medium">{detailsTarget.counseling_slot_start || '?'}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Session End</p>
                      <p className="text-sm font-medium">{detailsTarget.counseling_slot_end || '?'}</p>
                    </div>
                    <div className="sm:col-span-2">
                      <p className="text-xs text-muted-foreground">Booking UUID</p>
                      <p className="text-sm font-medium break-all">{detailsTarget.counseling_booking_uuid || '?'}</p>
                    </div>
                  </div>
                </div>
              )}

              {detailsTarget.failure_reason && (
                <div>
                  <p className="text-xs text-muted-foreground">Failure Reason</p>
                  <p className="text-sm text-destructive">{detailsTarget.failure_reason}</p>
                </div>
              )}
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setDetailsTarget(null)}>
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={target !== null} onOpenChange={open => !open && setTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Refund this payment?</DialogTitle>
            <DialogDescription>
              Refunding the full {target?.amount} {target?.currency} also cancels the enrolment and
              revokes course access. A smaller amount leaves access intact.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-3">
            {dialogError && <p className="text-sm text-destructive">{dialogError}</p>}
            <div className="space-y-1.5">
              <Label htmlFor="refund-amount">Amount</Label>
              <Input
                id="refund-amount"
                inputMode="decimal"
                value={amount}
                onChange={e => setAmount(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="refund-reason">Reason</Label>
              <Input
                id="refund-reason"
                placeholder="For the audit trail"
                value={reason}
                onChange={e => setReason(e.target.value)}
              />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setTarget(null)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={submitRefund} disabled={refund.isPending}>
              {refund.isPending ? 'RefundingÃ¢â‚¬Â¦' : 'Refund'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}





