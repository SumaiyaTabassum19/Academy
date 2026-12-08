import { createFileRoute, Link } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { toast } from 'sonner';
import {
  RiAddLine,
  RiCalendarScheduleLine,
  RiCheckLine,
  RiCloseLine,
  RiForbidLine,
  RiEditLine,
  RiDeleteBinLine,
} from '@remixicon/react';

import {
  bookingsQueryOptions,
  myBookingsQueryOptions,
  profileQueryOptions,
  currentUserRolesQueryOptions,
  slotsQueryOptions,
  useApplyToSlotMutation,
  useApproveBookingMutation,
  useCancelBookingMutation,
  useCancelSlotMutation,
  useUpdateSlotMutation,
  useDeleteSlotMutation,
  useRejectBookingMutation,
  useInitiatePaymentMutation,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import type { BookingStatus, SlotStatus } from '@/types/api';
import { CounselingBookingConversation } from '@/components/counseling/counseling-booking-conversation';

export const Route = createFileRoute('/_authenticated/counseling/')({
  // Not every role can see every section (e.g. students lack counseling:booking:list,
  // instructors lack counseling:booking:list_own) â€” allSettled so one 403 doesn't crash
  // the whole route. Each section's own useQuery below surfaces its own error state.
  loader: ({ context }) =>
    (async () => {
      const roleData = await context.queryClient.fetchQuery({ ...currentUserRolesQueryOptions, staleTime: 0 });
      const loaderRoles = roleData.roles ?? [];
      const loaderIsStudent = loaderRoles.includes('student');
      const loaderCanManage = loaderRoles.some(role =>
        ['instructor', 'admin', 'superadmin'].includes(role),
      );

      await Promise.allSettled([
        context.queryClient.ensureQueryData(slotsQueryOptions({ limit: 100 })),
        ...(loaderIsStudent
          ? [context.queryClient.ensureQueryData(myBookingsQueryOptions({ limit: 100 }))]
          : []),
        ...(loaderCanManage
          ? [context.queryClient.ensureQueryData(bookingsQueryOptions({ status: 'pending', limit: 100 }))]
          : []),
      ]);
    })(),
  component: CounselingPage,
});

const slotStatusConfig: Record<SlotStatus, { label: string; variant: 'default' | 'secondary' | 'outline' | 'destructive' }> = {
  open: { label: 'Open', variant: 'default' },
  pending: { label: 'Pending', variant: 'outline' },
  booked: { label: 'Booked', variant: 'secondary' },
  cancelled: { label: 'Cancelled', variant: 'destructive' },
};

const bookingStatusConfig: Record<BookingStatus, { label: string; variant: 'default' | 'secondary' | 'outline' | 'destructive' }> = {
  pending: { label: 'Pending', variant: 'outline' },
  approved: { label: 'Approved', variant: 'default' },
  rejected: { label: 'Rejected', variant: 'destructive' },
  cancelled: { label: 'Cancelled', variant: 'secondary' },
};

function formatDateTime(value: string | null) {
  if (!value) return 'â€”';
  return new Date(value).toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

function CounselingPage() {
  const [slotStatusFilter, setSlotStatusFilter] = useState<SlotStatus | ''>('');

  const { data: currentUser } = useQuery(profileQueryOptions);
  const { data: currentUserRoles } = useQuery(currentUserRolesQueryOptions);

  const roles = currentUserRoles?.roles ?? [];
  const isStudent = roles.includes('student');
  const isInstructor = roles.includes('instructor');
  const isAdmin = roles.includes('admin') || roles.includes('superadmin');
  const canManageSlots = isInstructor || isAdmin;
  const { data: slotsData, isLoading: slotsLoading, isError: slotsError } = useQuery(
    slotsQueryOptions({ limit: 100, ...(slotStatusFilter ? { status: slotStatusFilter } : {}) }),
  );
  const { data: myBookingsData, isLoading: myBookingsLoading, isError: myBookingsError } = useQuery({
    ...myBookingsQueryOptions({ limit: 100 }),
    enabled: isStudent,
  });
  const {
    data: pendingBookingsData,
    isLoading: pendingBookingsLoading,
    isError: pendingBookingsError,
  } = useQuery({
    ...bookingsQueryOptions({ status: 'pending', limit: 100 }),
    enabled: canManageSlots,
  });

  const applyMutation = useApplyToSlotMutation();
  const cancelSlotMutation = useCancelSlotMutation();
  const updateSlotMutation = useUpdateSlotMutation();
  const deleteSlotMutation = useDeleteSlotMutation();
  const cancelBookingMutation = useCancelBookingMutation();
  const approveMutation = useApproveBookingMutation();
  const rejectMutation = useRejectBookingMutation();
  const initiatePayment = useInitiatePaymentMutation();

  const slots = slotsData?.items ?? [];
  const myBookings = myBookingsData?.items ?? [];
  const pendingBookings = pendingBookingsData?.items ?? [];

  async function handlePayNow(bookingUuid: string) {
    try {
      const result = await initiatePayment.mutateAsync({
        counseling_booking_uuid: bookingUuid,
        idempotency_key: crypto.randomUUID(),
      });
      if (!result.redirect_url) {
        throw new Error('Payment gateway did not return a redirect URL.');
      }
      window.location.assign(result.redirect_url);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function handleApply(slotUuid: string) {
    try {
      await applyMutation.mutateAsync({ slot_uuid: slotUuid });
      toast.success('Applied to slot');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function handleEditSlot(slot: import('@/types/api').CounselingSlot) {
    const startValue = window.prompt(
      'Start time (ISO date/time)',
      slot.start_time,
    );
    if (startValue === null) return;

    const endValue = window.prompt(
      'End time (ISO date/time)',
      slot.end_time,
    );
    if (endValue === null) return;

    const startDate = new Date(startValue);
    const endDate = new Date(endValue);

    if (
      Number.isNaN(startDate.getTime()) ||
      Number.isNaN(endDate.getTime()) ||
      endDate <= startDate
    ) {
      toast.error('Please enter valid start and end times.');
      return;
    }

    const sessionMode = window.prompt(
      'Session mode: online or offline',
      slot.session_mode || 'online',
    );
    if (sessionMode === null) return;

    if (sessionMode !== 'online' && sessionMode !== 'offline') {
      toast.error('Session mode must be online or offline.');
      return;
    }

    const paymentFlow = window.prompt(
      'Payment flow: approval_first or payment_first',
      slot.payment_flow,
    );
    if (paymentFlow === null) return;

    if (
      paymentFlow !== 'approval_first' &&
      paymentFlow !== 'payment_first'
    ) {
      toast.error('Invalid payment flow.');
      return;
    }

    const data: import('@/types/api').UpdateSlotRequest = {
      start_time: startDate.toISOString(),
      end_time: endDate.toISOString(),
      session_mode: sessionMode,
      payment_flow: paymentFlow,
    };

    if (sessionMode === 'online') {
      const meetingUrl = window.prompt(
        'Meeting URL',
        slot.meeting_url || '',
      );
      if (meetingUrl === null) return;
      data.meeting_url = meetingUrl;
      data.venue_address = '';
    } else {
      const venueAddress = window.prompt(
        'Venue address',
        slot.venue_address || '',
      );
      if (venueAddress === null) return;
      data.venue_address = venueAddress;
      data.meeting_url = '';
    }

    try {
      await updateSlotMutation.mutateAsync({ uuid: slot.uuid, data });
      toast.success('Slot updated');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function handleArchiveSlot(uuid: string) {
    if (!window.confirm(
      'Archive this slot? It will be hidden from the active slots list. This cannot be undone from this screen.',
    )) {
      return;
    }

    try {
      await deleteSlotMutation.mutateAsync(uuid);
      toast.success('Slot archived');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function handleCancelSlot(uuid: string) {
    try {
      await cancelSlotMutation.mutateAsync(uuid);
      toast.success('Slot cancelled');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function handleCancelBooking(uuid: string) {
    try {
      await cancelBookingMutation.mutateAsync(uuid);
      toast.success('Booking cancelled');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function handleApprove(uuid: string) {
    try {
      await approveMutation.mutateAsync(uuid);
      toast.success('Booking approved');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  async function handleReject(uuid: string) {
    try {
      await rejectMutation.mutateAsync(uuid);
      toast.success('Booking rejected');
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <RiCalendarScheduleLine className="h-5 w-5 text-primary" />
          <h1 className="text-xl font-semibold text-foreground">Counseling</h1>
        </div>
        {canManageSlots && (
          <Button size="sm" asChild>
            <Link to="/counseling/new">
              <RiAddLine className="h-4 w-4 mr-1.5" />
              New Slot
            </Link>
          </Button>
        )}
      </div>

      {!slotsError && (
      <Card>
        <CardHeader>
          <CardTitle>Slots</CardTitle>
          <CardDescription>Open counseling slots available for booking.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <Select
              value={slotStatusFilter || 'all'}
              onValueChange={v => setSlotStatusFilter(v === 'all' ? '' : (v as SlotStatus))}
            >
              <SelectTrigger className="w-[160px]">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All statuses</SelectItem>
                <SelectItem value="open">Open</SelectItem>
                <SelectItem value="pending">Pending</SelectItem>
                <SelectItem value="booked">Booked</SelectItem>
                <SelectItem value="cancelled">Cancelled</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {slotsLoading ? (
            <div className="py-10 text-center text-muted-foreground animate-pulse">Loading slotsâ€¦</div>
          ) : slots.length === 0 ? (
            <div className="py-10 text-center text-muted-foreground">No slots found.</div>
          ) : (
            <div className="rounded-md border border-border overflow-x-auto">
              <table className="w-full min-w-[1350px] text-sm">
                <thead>
                  <tr className="bg-muted/50 border-b border-border">
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Start</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">End</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Package</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Duration</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Fee</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Payment Flow</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Session</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Instructor</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Status</th>
                    <th className="h-10 px-4 text-right font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {slots.map(slot => {
                    const status = slotStatusConfig[slot.status] ?? slotStatusConfig.open;
                    return (
                      <tr key={slot.uuid} className="hover:bg-muted/30 transition-colors">
                        <td className="px-4 py-3 text-foreground whitespace-nowrap">
                          {formatDateTime(slot.start_time)}
                        </td>
                        <td className="px-4 py-3 text-foreground whitespace-nowrap">
                          {formatDateTime(slot.end_time)}
                        </td>
                        <td className="px-4 py-3 text-foreground">
                          {slot.package_name || 'Legacy slot'}
                        </td>
                        <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                          {slot.duration_minutes ? `${slot.duration_minutes} min` : 'â€”'}
                        </td>
                        <td className="px-4 py-3 text-foreground whitespace-nowrap">
                          {slot.price === null || slot.price === undefined
                            ? 'â€”'
                            : Number(slot.price) === 0
                              ? 'Free'
                              : `${slot.currency || 'BDT'} ${Number(slot.price).toLocaleString()}`}
                        </td>
                        <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                          {slot.payment_flow === 'payment_first' ? 'Payment first' : 'Approval first'}
                        </td>
                        <td className="px-4 py-3 text-muted-foreground">
                          <div className="space-y-1">
                            <Badge variant="outline" className="text-xs">
                              {slot.session_mode === 'offline' ? 'Offline' : 'Online'}
                            </Badge>
                            {slot.session_mode === 'offline' ? (
                              <p className="max-w-[180px] whitespace-normal">
                                {slot.venue_address || 'Venue not specified'}
                              </p>
                            ) : slot.meeting_url ? (
                              <a
                                href={slot.meeting_url}
                                target="_blank"
                                rel="noreferrer"
                                className="block max-w-[180px] truncate text-primary underline"
                              >
                                Join meeting
                              </a>
                            ) : null}
                          </div>
                        </td>
                        <td className="px-4 py-3 text-muted-foreground">#{slot.instructor_id}</td>
                        <td className="px-4 py-3">
                          <Badge variant={status.variant} className="text-xs">
                            {status.label}
                          </Badge>
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center justify-end gap-1">
                            {isStudent && slot.status === 'open' && (
                              <Button
                                variant="outline"
                                size="sm"
                                className="h-8"
                                disabled={applyMutation.isPending}
                                onClick={() => handleApply(slot.uuid)}
                              >
                                Apply
                              </Button>
                            )}

                            {canManageSlots &&
                              (isAdmin || (isInstructor && currentUser?.id === slot.instructor_id)) &&
                              slot.status === 'open' && (
                                <>
                                  <Button
                                    variant="ghost"
                                    size="icon"
                                    className="h-8 w-8"
                                    title="Edit slot"
                                    disabled={updateSlotMutation.isPending}
                                    onClick={() => handleEditSlot(slot)}
                                  >
                                    <RiEditLine className="h-4 w-4" />
                                  </Button>
                                  <Button
                                    variant="ghost"
                                    size="icon"
                                    className="h-8 w-8 text-destructive hover:text-destructive"
                                    title="Archive slot"
                                    disabled={deleteSlotMutation.isPending}
                                    onClick={() => handleArchiveSlot(slot.uuid)}
                                  >
                                    <RiDeleteBinLine className="h-4 w-4" />
                                  </Button>
                                </>
                              )}

                            {canManageSlots &&
                              (isAdmin || (isInstructor && currentUser?.id === slot.instructor_id)) &&
                              (slot.status === 'open' || slot.status === 'pending') && (
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  className="h-8 w-8 text-destructive hover:text-destructive"
                                  title="Cancel slot"
                                  disabled={cancelSlotMutation.isPending}
                                  onClick={() => handleCancelSlot(slot.uuid)}
                                >
                                  <RiForbidLine className="h-4 w-4" />
                                </Button>
                              )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
      )}

      {isStudent && !myBookingsError && (
      <Card>
        <CardHeader>
          <CardTitle>My Bookings</CardTitle>
          <CardDescription>Slots you've applied to book.</CardDescription>
        </CardHeader>
        <CardContent>
          {myBookingsLoading ? (
            <div className="py-10 text-center text-muted-foreground animate-pulse">Loading bookingsâ€¦</div>
          ) : myBookings.length === 0 ? (
            <div className="py-10 text-center text-muted-foreground">
              You haven't applied to any slots yet.
            </div>
          ) : (
            <div className="rounded-md border border-border overflow-x-auto">
              <table className="w-full min-w-[1350px] text-sm">
                <thead>
                  <tr className="bg-muted/50 border-b border-border">
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Slot</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Status</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Payment Flow</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Payment Status</th>
                    <th className="h-10 px-4 text-right font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {myBookings.map(booking => {
                    const status = bookingStatusConfig[booking.status] ?? bookingStatusConfig.pending;
                    return (
                      <tr key={booking.uuid} className="hover:bg-muted/30 transition-colors">
                        <td className="px-4 py-3 text-muted-foreground">#{booking.slot_id}</td>
                        <td className="px-4 py-3">
                          <Badge variant={status.variant} className="text-xs">
                            {status.label}
                          </Badge>
                        </td>
                        <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                          {booking.payment_flow === 'payment_first' ? 'Payment first' : 'Approval first'}
                        </td>
                        <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                          {booking.payment_status.replaceAll('_', ' ')}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center justify-end gap-1">
                            {booking.payment_status === 'unpaid' &&
                              ((booking.payment_flow === 'approval_first' && booking.status === 'approved') ||
                               (booking.payment_flow === 'payment_first' && booking.status === 'pending')) && (
                                <Button
                                  size="sm"
                                  className="h-8"
                                  disabled={initiatePayment.isPending}
                                  onClick={() => handlePayNow(booking.uuid)}
                                >
                                  Pay Now
                                </Button>
                              )}
                            {(booking.status === 'pending' || booking.status === 'approved') && (
                              <Button
                                variant="ghost"
                                size="sm"
                                className="h-8 text-destructive hover:text-destructive"
                                disabled={cancelBookingMutation.isPending}
                                onClick={() => handleCancelBooking(booking.uuid)}
                              >
                                Cancel
                              </Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {myBookings.length > 0 && (
            <div className="space-y-3 pt-3">
              {myBookings.map(booking => (
                <div key={booking.uuid} className="rounded-md border border-border p-3">
                  <p className="mb-1 text-sm font-medium">
                    Booking #{booking.uuid.slice(0, 8)}
                  </p>
                  <CounselingBookingConversation bookingUuid={booking.uuid} />
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
      )}

      {canManageSlots && !pendingBookingsError && (
      <Card>
        <CardHeader>
          <CardTitle>Pending Applications</CardTitle>
          <CardDescription>Bookings awaiting your approval, for slots you instruct.</CardDescription>
        </CardHeader>
        <CardContent>
          {pendingBookingsLoading ? (
            <div className="py-10 text-center text-muted-foreground animate-pulse">Loading applicationsâ€¦</div>
          ) : pendingBookings.length === 0 ? (
            <div className="py-10 text-center text-muted-foreground">No pending applications.</div>
          ) : (
            <div className="rounded-md border border-border overflow-x-auto">
              <table className="w-full min-w-[1350px] text-sm">
                <thead>
                  <tr className="bg-muted/50 border-b border-border">
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Student</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Counseling Session</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Schedule</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Status</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Payment Flow</th>
                    <th className="h-10 px-4 text-left font-medium text-muted-foreground">Payment Status</th>
                    <th className="h-10 px-4 text-right font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {pendingBookings.map(booking => {
                    const status = bookingStatusConfig[booking.status] ?? bookingStatusConfig.pending;
                    return (
                      <tr key={booking.uuid} className="hover:bg-muted/30 transition-colors">
                        <td className="px-4 py-3">
                          <div className="font-medium text-foreground">
                            {booking.student_name || `Student #${booking.student_id}`}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            Booking #{booking.uuid.slice(0, 8)}
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <div className="font-medium text-foreground">
                            {booking.package_name || `Slot #${booking.slot_id}`}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            {booking.instructor_name || 'Instructor'}
                            {booking.duration_minutes ? ` Â· ${booking.duration_minutes} min` : ''}
                            {booking.session_mode ? ` Â· ${booking.session_mode}` : ''}
                          </div>
                          {booking.price != null && (
                            <div className="text-xs text-muted-foreground">
                              {booking.currency || 'BDT'} {booking.price}
                            </div>
                          )}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <div className="font-medium text-foreground">
                            {booking.start_time
                              ? new Date(booking.start_time).toLocaleDateString()
                              : 'Schedule pending'}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            {booking.start_time
                              ? new Date(booking.start_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                              : ''}
                            {booking.end_time
                              ? ` â€“ ${new Date(booking.end_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`
                              : ''}
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant={status.variant} className="text-xs">
                            {status.label}
                          </Badge>
                        </td>
                        <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                          {booking.payment_flow === 'payment_first' ? 'Payment first' : 'Approval first'}
                        </td>
                        <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                          {booking.payment_status.replaceAll('_', ' ')}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center justify-end gap-1">
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-8 w-8 text-primary hover:text-primary"
                              title="Approve"
                              disabled={
                                approveMutation.isPending ||
                                (booking.payment_flow === 'payment_first' &&
                                  booking.payment_status !== 'paid' &&
                                  booking.payment_status !== 'not_required')
                              }
                              onClick={() => handleApprove(booking.uuid)}
                            >
                              <RiCheckLine className="h-4 w-4" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-8 w-8 text-destructive hover:text-destructive"
                              title="Reject"
                              disabled={rejectMutation.isPending}
                              onClick={() => handleReject(booking.uuid)}
                            >
                              <RiCloseLine className="h-4 w-4" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {pendingBookings.length > 0 && (
            <div className="space-y-3 pt-3">
              {pendingBookings.map(booking => (
                <div key={booking.uuid} className="rounded-md border border-border p-3">
                  <p className="mb-1 text-sm font-medium">
                    {booking.student_name || `Student #${booking.student_id}`}
                    {' · '}Booking #{booking.uuid.slice(0, 8)}
                  </p>
                  <CounselingBookingConversation bookingUuid={booking.uuid} />
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
      )}
    </div>
  );
}



