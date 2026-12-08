import { useState, type FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';

import {
  consultancyAdminRequestsQueryOptions,
  consultancyAssignedRequestsQueryOptions,
  consultancyMyRequestsQueryOptions,
  consultancyProfilesQueryOptions,
  consultancyServicesQueryOptions,
  useAssignConsultancyRequestMutation,
  useCreateConsultancyRequestMutation,
  useUpdateAssignedConsultancyRequestStatusMutation,
  consultancyRequestMessagesQueryOptions,
  useSendConsultancyRequestMessageMutation,
  type ConsultancyMessageScope,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

type Props = {
  isAdmin: boolean;
  isInstructor: boolean;
  isStudent: boolean;
};

const statusLabels: Record<string, string> = {
  submitted: 'Submitted',
  reviewing: 'Reviewing',
  assigned: 'Assigned',
  awaiting_student: 'Awaiting student',
  in_progress: 'In progress',
  completed: 'Completed',
  rejected: 'Rejected',
  cancelled: 'Cancelled',
};

const nextStatuses: Record<string, string[]> = {
  assigned: ['reviewing', 'awaiting_student', 'in_progress', 'rejected'],
  reviewing: ['awaiting_student', 'in_progress', 'rejected'],
  awaiting_student: ['in_progress', 'rejected'],
  in_progress: ['awaiting_student', 'completed', 'rejected'],
};

function ConsultancyRequestConversation({
  requestUuid,
  scope,
}: {
  requestUuid: string;
  scope: ConsultancyMessageScope;
}) {
  const [message, setMessage] = useState("");
  const messagesQuery = useQuery(
    consultancyRequestMessagesQueryOptions(requestUuid, scope),
  );
  const sendMutation = useSendConsultancyRequestMessageMutation();

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = message.trim();
    if (!body) return;

    try {
      await sendMutation.mutateAsync({ requestUuid, scope, body });
      setMessage("");
      toast.success("Reply sent.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  return (
    <section className="space-y-3 border-t pt-3">
      <h4 className="text-sm font-semibold">Conversation</h4>
      {messagesQuery.isLoading && (
        <p className="text-xs text-muted-foreground">Loading messages...</p>
      )}
      {messagesQuery.isError && (
        <p className="text-xs text-destructive">Could not load conversation.</p>
      )}
      <div className="max-h-72 space-y-2 overflow-y-auto">
        {(messagesQuery.data ?? []).map((item) => (
          <div key={item.id} className="rounded-md border p-3">
            <div className="mb-1 flex items-center justify-between gap-2">
              <span className="text-xs font-semibold">
                {item.sender_role === "student" ? "Student" : "MTNS Team"}
              </span>
              <span className="text-xs text-muted-foreground">
                {new Date(item.created_at).toLocaleString()}
              </span>
            </div>
            <p className="whitespace-pre-wrap text-sm">{item.body}</p>
          </div>
        ))}
        {!messagesQuery.isLoading && !messagesQuery.isError &&
          (messagesQuery.data?.length ?? 0) === 0 && (
            <p className="text-xs text-muted-foreground">
              No messages yet. Start the conversation below.
            </p>
          )}
      </div>
      <form onSubmit={sendMessage} className="space-y-2">
        <textarea
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          maxLength={5000}
          rows={3}
          required
          placeholder="Write your reply..."
          className="w-full rounded-md border bg-background px-3 py-2 text-sm"
        />
        <Button
          type="submit"
          disabled={!message.trim() || sendMutation.isPending}
        >
          {sendMutation.isPending ? "Sending..." : "Send Reply"}
        </Button>
      </form>
    </section>
  );
}

function ConsultancyRequestManager({ isAdmin, isInstructor, isStudent }: Props) {
  const [serviceId, setServiceId] = useState('');
  const [subject, setSubject] = useState('');
  const [details, setDetails] = useState('');
  const [country, setCountry] = useState('');
  const [university, setUniversity] = useState('');
  const [timeline, setTimeline] = useState('');
  const [assignments, setAssignments] = useState<Record<string, string>>({});
  const [statusSelections, setStatusSelections] = useState<Record<string, string>>({});

  const servicesQuery = useQuery({
    ...consultancyServicesQueryOptions,
    enabled: isStudent && !isAdmin && !isInstructor,
  });
  const myRequestsQuery = useQuery({
    ...consultancyMyRequestsQueryOptions,
    enabled: isStudent && !isAdmin && !isInstructor,
  });
  const adminRequestsQuery = useQuery({
    ...consultancyAdminRequestsQueryOptions,
    enabled: isAdmin,
  });
  const assignedRequestsQuery = useQuery({
    ...consultancyAssignedRequestsQueryOptions,
    enabled: isInstructor && !isAdmin,
  });
  const profilesQuery = useQuery({
    ...consultancyProfilesQueryOptions(100),
    enabled: isAdmin,
  });

  const createMutation = useCreateConsultancyRequestMutation();
  const assignMutation = useAssignConsultancyRequestMutation();
  const statusMutation = useUpdateAssignedConsultancyRequestStatusMutation();

  async function submitRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!serviceId) {
      toast.error('Please select a Consultancy service.');
      return;
    }

    try {
      await createMutation.mutateAsync({
        service_id: Number(serviceId),
        subject: subject.trim(),
        details: details.trim(),
        target_country: country.trim() || null,
        target_university: university.trim() || null,
        preferred_timeline: timeline.trim() || null,
      });
      toast.success('Your Consultancy request has been submitted.');
      setServiceId('');
      setSubject('');
      setDetails('');
      setCountry('');
      setUniversity('');
      setTimeline('');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function assignRequest(requestUuid: string) {
    const profileId = Number(assignments[requestUuid]);
    if (!profileId) {
      toast.error('Please select a Consultant profile.');
      return;
    }
    try {
      await assignMutation.mutateAsync({
        requestUuid,
        consultantProfileId: profileId,
      });
      toast.success('Consultancy case assigned successfully.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function updateStatus(requestUuid: string) {
    const status = statusSelections[requestUuid];
    if (!status) return;
    try {
      await statusMutation.mutateAsync({ requestUuid, status });
      toast.success('Case status updated.');
      setStatusSelections((previous) => ({ ...previous, [requestUuid]: '' }));
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  const requests = isAdmin
    ? adminRequestsQuery.data ?? []
    : isInstructor
      ? assignedRequestsQuery.data ?? []
      : myRequestsQuery.data ?? [];

  const loading = isAdmin
    ? adminRequestsQuery.isLoading
    : isInstructor
      ? assignedRequestsQuery.isLoading
      : myRequestsQuery.isLoading;

  const profiles = profilesQuery.data?.items ?? [];

  return (
    <Card>
      <CardHeader>
        <CardTitle>Consultancy Requests & Cases</CardTitle>
        <CardDescription>
          {isAdmin
            ? 'Review student requests and assign them to published Consultants.'
            : isInstructor
              ? 'View and manage Consultancy cases assigned to you.'
              : 'Submit a request and follow its progress from here.'}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {isStudent && !isAdmin && !isInstructor && (
          <form onSubmit={submitRequest} className="space-y-4 rounded-lg border p-4">
            <h3 className="font-semibold">Submit a Consultancy Request</h3>

            <div className="space-y-1">
              <label htmlFor="consultancy-service" className="text-sm font-medium">Service</label>
              <select
                id="consultancy-service"
                value={serviceId}
                onChange={(event) => setServiceId(event.target.value)}
                required
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              >
                <option value="">Select a service</option>
                {(servicesQuery.data ?? []).map((service) => (
                  <option key={service.id} value={service.id}>{service.name}</option>
                ))}
              </select>
              {servicesQuery.isLoading && <p className="text-xs text-muted-foreground">Loading services...</p>}
              {servicesQuery.isError && <p className="text-xs text-destructive">Could not load services.</p>}
            </div>

            <div className="space-y-1">
              <label htmlFor="consultancy-subject" className="text-sm font-medium">Subject</label>
              <input
                id="consultancy-subject"
                value={subject}
                onChange={(event) => setSubject(event.target.value)}
                minLength={3}
                maxLength={240}
                required
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                placeholder="What do you need help with?"
              />
            </div>

            <div className="space-y-1">
              <label htmlFor="consultancy-details" className="text-sm font-medium">Details</label>
              <textarea
                id="consultancy-details"
                value={details}
                onChange={(event) => setDetails(event.target.value)}
                minLength={10}
                required
                rows={4}
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                placeholder="Describe your goals and what guidance you need..."
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1">
                <label htmlFor="consultancy-country" className="text-sm font-medium">Target country (optional)</label>
                <input id="consultancy-country" value={country} onChange={(event) => setCountry(event.target.value)} maxLength={120} className="w-full rounded-md border bg-background px-3 py-2 text-sm" />
              </div>
              <div className="space-y-1">
                <label htmlFor="consultancy-university" className="text-sm font-medium">Target university (optional)</label>
                <input id="consultancy-university" value={university} onChange={(event) => setUniversity(event.target.value)} maxLength={180} className="w-full rounded-md border bg-background px-3 py-2 text-sm" />
              </div>
              <div className="space-y-1 sm:col-span-2">
                <label htmlFor="consultancy-timeline" className="text-sm font-medium">Preferred timeline (optional)</label>
                <input id="consultancy-timeline" value={timeline} onChange={(event) => setTimeline(event.target.value)} maxLength={120} className="w-full rounded-md border bg-background px-3 py-2 text-sm" placeholder="e.g. Fall 2027 intake" />
              </div>
            </div>

            <Button type="submit" disabled={createMutation.isPending || servicesQuery.isLoading || (servicesQuery.data?.length ?? 0) === 0}>
              {createMutation.isPending ? 'Submitting...' : 'Submit Request'}
            </Button>
          </form>
        )}

        <div className="space-y-3">
          <h3 className="font-semibold">
            {isAdmin ? 'All Consultancy Requests' : isInstructor ? 'My Assigned Cases' : 'My Requests'}
          </h3>

          {loading && <p className="text-sm text-muted-foreground">Loading requests...</p>}
          {!loading && requests.length === 0 && (
            <p className="rounded-lg border p-4 text-sm text-muted-foreground">
              No Consultancy requests found.
            </p>
          )}

          {requests.map((request) => {
            const allowed = nextStatuses[request.status] ?? [];
            return (
              <div key={request.uuid} className="space-y-3 rounded-lg border p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-semibold">{request.subject}</p>
                    <p className="text-xs text-muted-foreground">
                      Request: {request.uuid.slice(0, 8)} ? Service ID: {request.service_id}
                    </p>
                  </div>
                  <span className="rounded-full border px-3 py-1 text-xs font-medium">
                    {statusLabels[request.status] ?? request.status}
                  </span>
                </div>

                <p className="whitespace-pre-wrap text-sm text-muted-foreground">{request.details}</p>

                <ConsultancyRequestConversation
                  requestUuid={request.uuid}
                  scope={isAdmin ? "admin" : isInstructor ? "assigned" : "me"}
                />

                <div className="grid gap-1 text-xs text-muted-foreground sm:grid-cols-2">
                  {request.target_country && <p>Country: {request.target_country}</p>}
                  {request.target_university && <p>University: {request.target_university}</p>}
                  {request.preferred_timeline && <p>Timeline: {request.preferred_timeline}</p>}
                  {request.created_at && <p>Submitted: {new Date(request.created_at).toLocaleString()}</p>}
                </div>

                {isAdmin && (
                  <div className="flex flex-col gap-2 border-t pt-3 sm:flex-row">
                    <select
                      value={assignments[request.uuid] ?? ''}
                      onChange={(event) => setAssignments((previous) => ({ ...previous, [request.uuid]: event.target.value }))}
                      className="min-w-0 flex-1 rounded-md border bg-background px-3 py-2 text-sm"
                    >
                      <option value="">Select published Consultant</option>
                      {profiles.filter((profile) => profile.is_published).map((profile) => (
                        <option key={profile.id} value={profile.id}>
                          {profile.display_name} ? {profile.professional_title}
                        </option>
                      ))}
                    </select>
                    <Button
                      type="button"
                      disabled={assignMutation.isPending || profilesQuery.isLoading}
                      onClick={() => void assignRequest(request.uuid)}
                    >
                      {assignMutation.isPending ? 'Assigning...' : 'Assign Consultant'}
                    </Button>
                  </div>
                )}

                {isInstructor && allowed.length > 0 && (
                  <div className="flex flex-col gap-2 border-t pt-3 sm:flex-row">
                    <select
                      value={statusSelections[request.uuid] ?? ''}
                      onChange={(event) => setStatusSelections((previous) => ({ ...previous, [request.uuid]: event.target.value }))}
                      className="min-w-0 flex-1 rounded-md border bg-background px-3 py-2 text-sm"
                    >
                      <option value="">Choose next status</option>
                      {allowed.map((status) => (
                        <option key={status} value={status}>{statusLabels[status] ?? status}</option>
                      ))}
                    </select>
                    <Button
                      type="button"
                      disabled={statusMutation.isPending || !statusSelections[request.uuid]}
                      onClick={() => void updateStatus(request.uuid)}
                    >
                      {statusMutation.isPending ? 'Updating...' : 'Update Status'}
                    </Button>
                  </div>
                )}

                {request.history.length > 0 && (
                  <details className="border-t pt-3">
                    <summary className="cursor-pointer text-sm font-medium">Status history</summary>
                    <ol className="mt-2 space-y-2 text-xs text-muted-foreground">
                      {request.history.map((entry, index) => (
                        <li key={`${entry.at ?? 'event'}-${index}`}>
                          <span className="font-medium text-foreground">{statusLabels[entry.status ?? ''] ?? entry.status ?? 'Update'}</span>
                          {entry.at ? ` ? ${new Date(entry.at).toLocaleString()}` : ''}
                        </li>
                      ))}
                    </ol>
                  </details>
                )}
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

export { ConsultancyRequestManager };
