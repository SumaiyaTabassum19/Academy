import { ServiceDeliverablesManager } from "@/components/service-deliverables-manager";
import { createFileRoute } from '@tanstack/react-router';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { RiComputerLine, RiSearchLine, RiEyeLine } from '@remixicon/react';
import { api, getApiErrorMessage } from '@/lib/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import type { ApiResponse } from '@/types/api';
import { currentUserPermissionsQueryOptions } from '@/lib/queries';

export const Route = createFileRoute('/_authenticated/rd-service-requests')({
  component: RDServiceRequestsPage,
});

type Status = 'received' | 'reviewing' | 'contacted' | 'quoted' | 'in_progress' | 'completed' | 'rejected';
type CommunicationHistoryEntry = {
  type?: string;
  channel?: string;
  recipient?: string;
  subject?: string;
  status?: string;
  sent_at?: string | null;
};

type RDRequest = {
  uuid: string;
  name: string;
  email: string;
  phone: string | null;
  audience_type: string;
  organization: string | null;
  service: string;
  project_title: string | null;
  details: string;
  budget: string | null;
  timeline: string | null;
  status: Status;
  payment_summary?: string;
  admin_note: string | null;
  created_at: string;
  updated_at: string;
  status_changed_at: string | null;
  verification_email_sent?: boolean;
  verification_email_sent_at?: string | null;
  verification_email_channel?: string | null;
  communication_history?: CommunicationHistoryEntry[];
};

type RequestList = {
  items: RDRequest[];
  total: number;
  offset: number;
  limit: number;
};

type RDQuotation = {
  uuid: string;
  version: number;
  total_amount: string;
  advance_amount: string;
  final_amount: string;
  currency: string;
  validity_date: string | null;
  terms: string | null;
  proposal_scope: string | null;
  estimated_duration: string | null;
  status: string;
  accepted_at: string | null;
  created_at: string | null;
};

type CreateQuotationResponse = {
  quotation: RDQuotation;
  tracking_token: string;
  tracking_path: string;
  tracking_expires_at: string;
};

type RDProject = {
  uuid: string;
  project_code: string;
  status: 'active' | 'on_hold' | 'completed' | 'cancelled';
  start_date: string | null;
  target_date: string | null;
  completed_at: string | null;
  project_manager_user_id: number | null;
  internal_notes: string | null;
  created_at: string;
  updated_at: string;
};

type RDMilestone = {
  uuid: string;
  title: string;
  description: string | null;
  sequence: number;
  status: 'pending' | 'in_progress' | 'completed' | 'blocked';
  due_date: string | null;
  completed_at: string | null;
  deliverable_storage_key: string | null;
  created_at: string;
  updated_at: string;
};


const SERVICES = [
  ['research-consultation', 'Research Consultation'],
  ['literature-review', 'Literature Review'],
  ['research-methodology', 'Research Methodology'],
  ['data-analysis', 'Data Analysis'],
  ['ai-ml-research-development', 'AI / ML Research & Development'],
  ['software-research-development', 'Software Research & Development'],
  ['product-innovation', 'Product Innovation'],
  ['feasibility-study', 'Feasibility Study'],
] as const;

const LABELS: Record<Status, string> = {
  received: 'Received',
  reviewing: 'Reviewing',
  contacted: 'Contacted',
  quoted: 'Quoted',
  in_progress: 'In Progress',
  completed: 'Completed',
  rejected: 'Rejected',
};


const AUDIENCE_LABELS: Record<string, string> = {
  individual: 'Individual',
  student_researcher: 'Student / Researcher',
  university: 'University',
  business: 'Business',
  institution: 'Institution',
};

function serviceName(slug: string) {
  return SERVICES.find(([key]) => key === slug)?.[1] ?? slug;
}

function dateLabel(value: string | null | undefined) {
  return value ? new Date(value).toLocaleString() : 'Ã¢â‚¬â€';
}

function money(value: string | number, currency = 'BDT') {
  return `${currency} ${Number(value).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function RDServiceRequestsPage() {
  const permissionsQuery = useQuery(currentUserPermissionsQueryOptions);
  const canManage = Boolean(permissionsQuery.data?.is_superuser === true || permissionsQuery.data?.permissions?.includes('rd_service_request:update'));
  const qc = useQueryClient();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [service, setService] = useState('');
  const [offset, setOffset] = useState(0);
  const [selectedUuid, setSelectedUuid] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "offer" | "project" | "delivery">("overview");
  useEffect(() => { setActiveTab("overview"); }, [selectedUuid]);
  const [nextStatus, setNextStatus] = useState<Status | ''>('');
  const [adminNote, setAdminNote] = useState('');
  const [quoteTotal, setQuoteTotal] = useState('');
  const [offerMode, setOfferMode] = useState<"quotation" | "direct_payment" | "free_service">("quotation");
  const [verificationEmailSending, setVerificationEmailSending] = useState(false);
  const [quoteAdvance, setQuoteAdvance] = useState('');
  const [quoteValidity, setQuoteValidity] = useState('');
  const [quoteScope, setQuoteScope] = useState('');
  const [quoteDuration, setQuoteDuration] = useState('');
  const [quoteTerms, setQuoteTerms] = useState('');
  const [trackingLink, setTrackingLink] = useState('');

  const [projectCode, setProjectCode] = useState('');
  const [projectStartDate, setProjectStartDate] = useState('');
  const [projectTargetDate, setProjectTargetDate] = useState('');
  const [projectNotes, setProjectNotes] = useState('');

  const [milestoneTitle, setMilestoneTitle] = useState('');
  const [milestoneDescription, setMilestoneDescription] = useState('');
  const [milestoneSequence, setMilestoneSequence] = useState('1');
  const [milestoneDueDate, setMilestoneDueDate] = useState('');

  const limit = 20;

  const listQuery = useQuery({
    queryKey: ['rd-service-requests', { search, status, service, offset, limit }],
    queryFn: async () => {
      const params = new URLSearchParams({ offset: String(offset), limit: String(limit) });
      if (search.trim()) params.set('search', search.trim());
      if (status) params.set('status', status);
      if (service) params.set('service', service);
      const res = await api.get<ApiResponse<RequestList>>(
        `/rd-services/requests?${params}`,
      );
      return res.data.data;
    },
  });

  const detailQuery = useQuery({
    queryKey: ['rd-service-requests', selectedUuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<RDRequest>>(
        `/rd-services/requests/${selectedUuid}`,
      );
      return res.data.data;
    },
    enabled: Boolean(selectedUuid),
  });

  const quotationsQuery = useQuery({
    queryKey: ['rd-service-quotations', selectedUuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<RDQuotation[]>>(
        `/rd-services/requests/${selectedUuid}/quotations`,
      );
      return res.data.data;
    },
    enabled: Boolean(selectedUuid),
  });

  const projectQuery = useQuery({
    queryKey: ['rd-service-project', selectedUuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<RDProject | null>>(
        `/rd-services/requests/${selectedUuid}/project`,
      );
      return res.data.data;
    },
    enabled: Boolean(selectedUuid),
  });

  const milestonesQuery = useQuery({
    queryKey: ['rd-service-milestones', projectQuery.data?.uuid],
    queryFn: async () => {
      const projectUuid = projectQuery.data?.uuid;
      if (!projectUuid) throw new Error('Project not found.');
      const res = await api.get<ApiResponse<RDMilestone[]>>(
        `/rd-services/projects/${projectUuid}/milestones`,
      );
      return res.data.data;
    },
    enabled: Boolean(projectQuery.data?.uuid),
  });

  const quotationMutation = useMutation({
    mutationFn: async () => {
      if (!selectedUuid) throw new Error('Select a request first.');
      const res = await api.post<ApiResponse<CreateQuotationResponse>>(
        `/rd-services/requests/${selectedUuid}/quotations`,
        {
          offer_mode: offerMode,
          total_amount: offerMode === "free_service" ? "0" : quoteTotal,
          advance_amount: offerMode === "free_service" ? "0" : quoteAdvance,
          validity_date: quoteValidity ? new Date(quoteValidity).toISOString() : null,
          proposal_scope: quoteScope.trim() || null,
          estimated_duration: quoteDuration.trim() || null,
          terms: quoteTerms.trim() || null,
        },
      );
      return res.data.data;
    },
    onSuccess: async result => {
      const publicBase = import.meta.env.VITE_PUBLIC_WEB_URL || 'http://localhost:3000';
      setTrackingLink(new URL(result.tracking_path, publicBase).toString());
      toast.success(
        offerMode === "free_service"
          ? `R&D Free Service v${result.quotation.version} emailed successfully. No payment is required.`
          : offerMode === "direct_payment"
            ? `R&D direct payment offer v${result.quotation.version} emailed successfully. Payment is now available to the customer.`
            : `R&D quotation v${result.quotation.version} emailed successfully. Customer acceptance is required before payment.`,
      );
      setQuoteTotal('');
      setQuoteAdvance('');
      setQuoteValidity('');
      setQuoteScope('');
      setQuoteDuration('');
      setQuoteTerms('');
      await qc.invalidateQueries({ queryKey: ['rd-service-quotations', selectedUuid] });
      await qc.invalidateQueries({ queryKey: ['rd-service-requests'] });
      await qc.invalidateQueries({ queryKey: ['rd-service-requests', selectedUuid] });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const updateMutation = useMutation({
    mutationFn: async (data: { uuid: string; status: Status; admin_note: string }) => {
      const res = await api.patch<ApiResponse<RDRequest>>(
        `/rd-services/requests/${data.uuid}/status`,
        { status: data.status, admin_note: data.admin_note },
      );
      return res.data.data;
    },
    onSuccess: async updated => {
      toast.success('R&D request updated successfully.');
      setNextStatus('');
      qc.setQueryData(['rd-service-requests', updated.uuid], updated);
      await qc.invalidateQueries({ queryKey: ['rd-service-requests'] });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const createProjectMutation = useMutation({
    mutationFn: async () => {
      if (!selectedUuid) throw new Error('Select a request first.');
      const res = await api.post<ApiResponse<RDProject>>(
        `/rd-services/requests/${selectedUuid}/project`,
        {
          project_code: projectCode.trim(),
          start_date: projectStartDate
            ? new Date(projectStartDate).toISOString()
            : null,
          target_date: projectTargetDate
            ? new Date(projectTargetDate).toISOString()
            : null,
          internal_notes: projectNotes.trim() || null,
        },
      );
      return res.data.data;
    },
    onSuccess: async () => {
      toast.success('R&D project created successfully.');
      setProjectCode('');
      setProjectStartDate('');
      setProjectTargetDate('');
      setProjectNotes('');
      await qc.invalidateQueries({ queryKey: ['rd-service-project', selectedUuid] });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const createMilestoneMutation = useMutation({
    mutationFn: async () => {
      const projectUuid = projectQuery.data?.uuid;
      if (!projectUuid) throw new Error('Create a project first.');
      const res = await api.post<ApiResponse<RDMilestone>>(
        `/rd-services/projects/${projectUuid}/milestones`,
        {
          title: milestoneTitle.trim(),
          description: milestoneDescription.trim() || null,
          sequence: Number(milestoneSequence),
          due_date: milestoneDueDate
            ? new Date(milestoneDueDate).toISOString()
            : null,
        },
      );
      return res.data.data;
    },
    onSuccess: async () => {
      toast.success('Milestone created successfully.');
      setMilestoneTitle('');
      setMilestoneDescription('');
      setMilestoneDueDate('');
      setMilestoneSequence(String((milestonesQuery.data?.length ?? 0) + 2));
      await qc.invalidateQueries({
        queryKey: ['rd-service-milestones', projectQuery.data?.uuid],
      });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const updateMilestoneMutation = useMutation({
    mutationFn: async (data: {
      uuid: string;
      status: RDMilestone['status'];
    }) => {
      const res = await api.patch<ApiResponse<{
        uuid: string;
        status: RDMilestone['status'];
        has_deliverable: boolean;
        completed_at: string | null;
      }>>(
        `/rd-services/milestones/${data.uuid}`,
        { status: data.status },
      );
      return res.data.data;
    },
    onSuccess: async () => {
      toast.success('Milestone status updated.');
      await qc.invalidateQueries({
        queryKey: ['rd-service-milestones', projectQuery.data?.uuid],
      });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const request = detailQuery.data;

  useEffect(() => {
    if (request) {
      setNextStatus('');
      setAdminNote(request.admin_note ?? '');
      setTrackingLink('');
    }
  }, [request?.uuid, request?.admin_note]);

  const items = listQuery.data?.items ?? [];
  const total = listQuery.data?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / limit));
  const currentPage = Math.floor(offset / limit) + 1;

  function filter(setter: (value: string) => void, value: string) {
    setter(value);
    setOffset(0);
  }

  async function saveUpdate() {
    if (!request || !nextStatus) return;
    await updateMutation.mutateAsync({
      uuid: request.uuid,
      status: nextStatus,
      admin_note: adminNote,
    });
  }

  if (permissionsQuery.isLoading) {
    return <div className="px-4 py-8 text-sm text-muted-foreground">Loading permissions...</div>;
  }

  if (permissionsQuery.isError || !permissionsQuery.data) {
    return <div className="px-4 py-8 text-sm text-destructive">Could not verify your access permissions. Please refresh the page.</div>;
  }

  if (!canManage) {
    return (
      <div className="space-y-5 px-4 py-5 sm:px-8 sm:py-6">
        <h1 className="text-xl font-semibold">My R&D Service Requests</h1>

        {listQuery.isLoading ? (
          <p className="py-8 text-sm text-muted-foreground">Loading requests...</p>
        ) : listQuery.isError ? (
          <p className="py-8 text-sm text-destructive">Could not load R&D service requests.</p>
        ) : items.length === 0 ? (
          <p className="py-8 text-sm text-muted-foreground">No R&D service requests found.</p>
        ) : (
          <div className="space-y-3">
            {items.map(item => (
              <div key={item.uuid} className="grid gap-3 rounded-lg border p-4 sm:grid-cols-3">
                <div className="min-w-0">
                  <p className="text-xs text-muted-foreground">Service Name</p>
                  <p className="mt-1 font-medium">{serviceName(item.service)}</p>
                </div>
                <div className="min-w-0">
                  <p className="text-xs text-muted-foreground">Payment</p>
                  <p className="mt-1 font-medium">{item.payment_summary ?? 'Unpaid'}</p>
                </div>
                <div className="min-w-0">
                  <p className="text-xs text-muted-foreground">Service Status</p>
                  <p className="mt-1 font-medium">{LABELS[item.status] ?? item.status}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }
  return (
    <div className="space-y-6 px-4 py-5 sm:px-8 sm:py-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <RiComputerLine className="h-5 w-5 text-primary" />
          <div>
            <h1 className="text-xl font-semibold">R&D Service Requests</h1>
            <p className="text-sm text-muted-foreground">
              Review research enquiries, prepare proposals and manage customer requests.
            </p>
          </div>
        </div>
        <Badge variant="secondary">{total} total requests</Badge>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[220px] flex-1">
          <RiSearchLine className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            value={search}
            onChange={e => filter(setSearch, e.target.value)}
            placeholder="Search name, email, phone or project..."
            className="h-10 w-full rounded-md border border-input bg-background pl-9 pr-3 text-sm"
          />
        </div>
        <select
          value={status}
          onChange={e => filter(setStatus, e.target.value)}
          className="h-10 rounded-md border border-input bg-background px-3 text-sm"
        >
          <option value="">All statuses</option>
          {Object.entries(LABELS).map(([key, label]) => (
            <option key={key} value={key}>{label}</option>
          ))}
        </select>
        <select
          value={service}
          onChange={e => filter(setService, e.target.value)}
          className="h-10 max-w-[260px] rounded-md border border-input bg-background px-3 text-sm"
        >
          <option value="">All R&D services</option>
          {SERVICES.map(([key, label]) => (
            <option key={key} value={key}>{label}</option>
          ))}
        </select>
        {(search || status || service) && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setSearch('');
              setStatus('');
              setService('');
              setOffset(0);
            }}
          >
            Clear filters
          </Button>
        )}
      </div>

      <div className="overflow-x-auto rounded-md border border-border">
        <table className="w-full min-w-[900px] text-sm">
          <thead>
            <tr className="border-b border-border bg-muted/50 text-left text-muted-foreground">
              <th className="px-4 py-3 font-medium">Request</th>
              <th className="px-4 py-3 font-medium">Audience</th>
              <th className="px-4 py-3 font-medium">Service</th>
              <th className="px-4 py-3 font-medium">Submitted</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 text-right font-medium">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {listQuery.isLoading ? (
              <tr><td colSpan={6} className="px-4 py-12 text-center text-muted-foreground">Loading requests...</td></tr>
            ) : listQuery.isError ? (
              <tr><td colSpan={6} className="px-4 py-12 text-center text-destructive">Could not load R&D requests.</td></tr>
            ) : items.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-12 text-center text-muted-foreground">No R&D service requests found.</td></tr>
            ) : items.map(item => (
              <tr key={item.uuid} className="hover:bg-muted/30">
                <td className="px-4 py-3">
                  <p className="font-medium">{item.project_title || serviceName(item.service)}</p>
                  <p className="text-muted-foreground">{item.name} . {item.email}</p>
                </td>
                <td className="px-4 py-3 text-muted-foreground">
                  {AUDIENCE_LABELS[item.audience_type] ?? item.audience_type}
                </td>
                <td className="px-4 py-3 text-muted-foreground">{serviceName(item.service)}</td>
                <td className="px-4 py-3 text-muted-foreground">{dateLabel(item.created_at)}</td>
                <td className="px-4 py-3">
                  <Badge variant={item.status === 'completed' ? 'default' : item.status === 'rejected' ? 'destructive' : 'secondary'}>
                    {LABELS[item.status]}
                  </Badge>
                </td>
                <td className="px-4 py-3 text-right">
                  <Button variant="outline" size="sm" onClick={() => setSelectedUuid(item.uuid)}>
                    <RiEyeLine className="mr-1.5 h-4 w-4" />View
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-muted-foreground">
        <span>{total ? `Showing ${offset + 1}-${Math.min(offset + items.length, total)} of ${total}` : 'No results'}</span>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" disabled={offset === 0 || listQuery.isFetching} onClick={() => setOffset(v => Math.max(0, v - limit))}>Previous</Button>
          <span>Page {currentPage} of {pages}</span>
          <Button variant="outline" size="sm" disabled={offset + limit >= total || listQuery.isFetching} onClick={() => setOffset(v => v + limit)}>Next</Button>
        </div>
      </div>

      {selectedUuid && (
        <section className="space-y-4 rounded-lg border border-border bg-card p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold">R&D Request Details</h2>
            <Button variant="ghost" size="sm" onClick={() => setSelectedUuid(null)}>Close</Button>
          </div>
          {detailQuery.isLoading ? (
            <p className="py-6 text-sm text-muted-foreground">Loading details...</p>
          ) : detailQuery.isError || !request ? (
            <p className="py-6 text-sm text-destructive">Could not load this request.</p>
          ) : (
            <>
              <div role="tablist" aria-label="Request sections" className="flex flex-wrap gap-2 border-b border-border pb-3">
                <button type="button" role="tab" aria-selected={activeTab === "overview"} onClick={() => setActiveTab("overview")} className={`rounded-md px-4 py-2 text-sm font-medium ${activeTab === "overview" ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground hover:bg-muted/70"}`}>Overview</button>
                <button type="button" role="tab" aria-selected={activeTab === "offer"} onClick={() => setActiveTab("offer")} className={`rounded-md px-4 py-2 text-sm font-medium ${activeTab === "offer" ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground hover:bg-muted/70"}`}>Offer &amp; Payment</button>
                <button type="button" role="tab" aria-selected={activeTab === "project"} onClick={() => setActiveTab("project")} className={`rounded-md px-4 py-2 text-sm font-medium ${activeTab === "project" ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground hover:bg-muted/70"}`}>Project Workspace</button>
                <button type="button" role="tab" aria-selected={activeTab === "delivery"} onClick={() => setActiveTab("delivery")} className={`rounded-md px-4 py-2 text-sm font-medium ${activeTab === "delivery" ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground hover:bg-muted/70"}`}>Delivery</button>
              </div>
{activeTab === "overview" && (
<div className="space-y-4">
<div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <div><p className="text-xs text-muted-foreground">Contact name</p><p className="font-medium">{request.name}</p></div>
                <div><p className="text-xs text-muted-foreground">Email</p><a className="text-primary hover:underline" href={`mailto:${request.email}`}>{request.email}</a></div>
                <div><p className="text-xs text-muted-foreground">Phone</p><p>{request.phone || 'Not provided'}</p></div>
                <div><p className="text-xs text-muted-foreground">Audience</p><p>{AUDIENCE_LABELS[request.audience_type] ?? request.audience_type}</p></div>
                <div><p className="text-xs text-muted-foreground">Organization</p><p>{request.organization || 'Not provided'}</p></div>
                <div><p className="text-xs text-muted-foreground">Service</p><p>{serviceName(request.service)}</p></div>
                <div><p className="text-xs text-muted-foreground">Project title</p><p>{request.project_title || 'Not provided'}</p></div>
                <div><p className="text-xs text-muted-foreground">Submitted</p><p>{dateLabel(request.created_at)}</p></div>
                <div><p className="text-xs text-muted-foreground">Budget</p><p>{request.budget || 'Not provided'}</p></div>
                <div><p className="text-xs text-muted-foreground">Timeline</p><p>{request.timeline || 'Not provided'}</p></div>
                <div><p className="text-xs text-muted-foreground">Current status</p><Badge variant="secondary">{LABELS[request.status]}</Badge></div>
              </div>

              <div>
                <p className="mb-1 text-xs text-muted-foreground">Research / project details</p>
                <p className="whitespace-pre-wrap rounded-md bg-muted/40 p-3 text-sm">{request.details}</p>
              </div>

              <div className="space-y-3 rounded-md border border-border p-4">
                <div>
                  <h3 className="font-semibold">Email Verification</h3>
                  <p className="text-sm text-muted-foreground">
                    {request.verification_email_sent
                      ? `Verification email delivered on ${dateLabel(request.verification_email_sent_at || '')}`
                      : 'Verification email has not been delivered yet.'}
                  </p>
                </div>

                <div className="border-t border-border pt-3">
                  <h3 className="mb-3 font-semibold">Communication History</h3>

                  {request.communication_history?.length ? (
                    <div className="space-y-3">
                      {request.communication_history.map((entry, index) => (
                        <div
                          key={`${entry.type || 'communication'}-${entry.sent_at || index}-${index}`}
                          className="rounded-md bg-muted/30 p-3 text-sm"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <p className="font-medium">
                              {(entry.type || 'Communication').replace(/_/g, ' ')}
                            </p>
                            <Badge variant="secondary">
                              {entry.status || 'Recorded'}
                            </Badge>
                          </div>
                          <div className="mt-2 grid gap-1 text-muted-foreground sm:grid-cols-2">
                            <p>Channel: {entry.channel || ','}</p>
                            <p>Recipient: {entry.recipient || ','}</p>
                            <p className="sm:col-span-2">Subject: {entry.subject || ','}</p>
                            <p className="sm:col-span-2">
                              Sent: {entry.sent_at ? dateLabel(entry.sent_at) : ','}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      No communication history recorded yet.
                    </p>
                  )}
                </div>
              </div>

              
</div>
)}{activeTab === "offer" && (
<div className="space-y-4">
<div className="space-y-4 border-t border-border pt-4">
                <div>
                  <h3 className="font-semibold">{offerMode === "direct_payment" ? "Direct Payment Offer" : "Quotation & Proposal"}</h3>
                  <p className="text-sm text-muted-foreground">
                    {offerMode === "direct_payment" ? "Send a payment offer with the R&D scope to the registered email. Payment unlocks only after successful email delivery." : "Send the R&D proposal and quotation to the registered email. The customer must accept it before payment is enabled."}
                  </p>
                </div>

                <div className="mb-4">
  <button
    type="button"
    disabled={!selectedUuid || verificationEmailSending}
    onClick={async () => {
      if (!selectedUuid) return;
      setVerificationEmailSending(true);
      try {
        await api.post(`/rd-services/requests/${selectedUuid}/verification-email`);
        toast.success("Verification email delivered successfully.");
        await qc.invalidateQueries();
      } catch {
        toast.error("Verification email could not be delivered. Check the email provider configuration.");
      } finally {
        setVerificationEmailSending(false);
      }
    }}
    className="rounded-md border border-blue-600 px-4 py-2 text-sm font-semibold text-blue-700 hover:bg-blue-50 disabled:opacity-50"
  >
    {verificationEmailSending ? "Sending..." : "Send Verification Email"}
  </button>
</div>

                {['reviewing', 'contacted', 'quoted'].includes(request.status) ? (
                  <div className="grid gap-3 rounded-md bg-muted/30 p-4 md:grid-cols-2">
                    <label className="space-y-1 text-sm">
                      <span className="font-medium">Total amount (BDT)</span>
                      
<div className="space-y-2">
  
<label className="text-sm font-medium" htmlFor="service-offer-mode">Offer Type</label>
  <select
    id="service-offer-mode"
    value={offerMode}
    onChange={(event) => setOfferMode(event.target.value as "quotation" | "direct_payment" | "free_service")}
    className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
  >
    <option value="quotation">Quotation - User Acceptance Required</option>
    <option value="direct_payment">Direct Payment Offer - Payment After Email Delivery</option>
    <option value="free_service">Free Service - No Payment Required</option>
  </select>
</div>
<input type="number" min="0.01" step="0.01" required={offerMode !== "free_service"} disabled={offerMode === "free_service"} value={offerMode === "free_service" ? "0" : quoteTotal}
                        onChange={e => setQuoteTotal(e.target.value)}
                        className="h-10 w-full rounded-md border border-input bg-background px-3" />
                    </label>
                    <label className="space-y-1 text-sm">
                      <span className="font-medium">Advance amount (BDT)</span>
                      <input type="number" min="0.01" step="0.01" required={offerMode !== "free_service"} disabled={offerMode === "free_service"} value={offerMode === "free_service" ? "0" : quoteAdvance}
                        onChange={e => setQuoteAdvance(e.target.value)}
                        className="h-10 w-full rounded-md border border-input bg-background px-3" />
                    </label>
                    <label className="space-y-1 text-sm">
                      <span className="font-medium">Valid until (optional)</span>
                      <input type="datetime-local" value={quoteValidity}
                        onChange={e => setQuoteValidity(e.target.value)}
                        className="h-10 w-full rounded-md border border-input bg-background px-3" />
                    </label>
                    <label className="space-y-1 text-sm">
                      <span className="font-medium">Estimated duration (optional)</span>
                      <input type="text" maxLength={200} value={quoteDuration}
                        onChange={e => setQuoteDuration(e.target.value)}
                        placeholder="e.g. 4-6 weeks"
                        className="h-10 w-full rounded-md border border-input bg-background px-3" />
                    </label>
                    <label className="space-y-1 text-sm md:col-span-2">
                      <span className="font-medium">Proposal scope (optional)</span>
                      <textarea rows={5} maxLength={20000} value={quoteScope}
                        onChange={e => setQuoteScope(e.target.value)}
                        placeholder="Research objectives, methodology, scope of work, deliverables and exclusions..."
                        className="w-full rounded-md border border-input bg-background px-3 py-2" />
                    </label>
                    <label className="space-y-1 text-sm md:col-span-2">
                      <span className="font-medium">Quotation terms (optional)</span>
                      <textarea rows={3} maxLength={10000} value={quoteTerms}
                        onChange={e => setQuoteTerms(e.target.value)}
                        placeholder="Payment terms, revision policy, confidentiality, delivery and support terms..."
                        className="w-full rounded-md border border-input bg-background px-3 py-2" />
                    </label>
                    <div className="md:col-span-2">
                      <Button
                        onClick={() => quotationMutation.mutate()}
                        disabled={quotationMutation.isPending || (offerMode !== "free_service" && (
                          !quoteTotal || !quoteAdvance || Number(quoteTotal) <= 0 ||
                          Number(quoteAdvance) <= 0 || Number(quoteAdvance) > Number(quoteTotal)
                        ))}
                      >
                        {quotationMutation.isPending
                          ? (offerMode === "free_service" ? "Sending Free Service confirmation..." : offerMode === "direct_payment" ? "Sending payment offer..." : "Sending proposal...")
                          : (offerMode === "free_service" ? "Confirm Free Service" : offerMode === "direct_payment" ? "Send direct payment offer" : "Send proposal & quotation")}
                      </Button>
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">
                    Proposal creation is available while the request is reviewing, contacted, or quoted.
                  </p>
                )}

                {trackingLink && (
                  <div className="space-y-2 rounded-md border border-primary/30 p-3">
                    <p className="text-sm font-medium">New customer tracking link</p>
                    <p className="break-all text-sm text-muted-foreground">{trackingLink}</p>
                    <Button variant="outline" size="sm" onClick={async () => {
                      try {
                        await navigator.clipboard.writeText(trackingLink);
                        toast.success('Tracking link copied.');
                      } catch {
                        toast.error('Could not copy automatically. Select and copy the link.');
                      }
                    }}>Copy tracking link</Button>
                    <p className="text-xs text-muted-foreground">
                      The private link is shown only after proposal creation. Share it securely with the customer.
                    </p>
                  </div>
                )}

                <div className="space-y-2">
                  <h4 className="text-sm font-medium">Quotation history</h4>
                  {quotationsQuery.isLoading ? (
                    <p className="text-sm text-muted-foreground">Loading quotations...</p>
                  ) : quotationsQuery.isError ? (
                    <p className="text-sm text-destructive">Could not load quotation history.</p>
                  ) : (quotationsQuery.data ?? []).length === 0 ? (
                    <p className="text-sm text-muted-foreground">No quotations created yet.</p>
                  ) : (
                    <div className="space-y-2">
                      {(quotationsQuery.data ?? []).map(quote => (
                        <div key={quote.uuid} className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-border p-3 text-sm">
                          <div>
                            <p className="font-medium">Version {quote.version} . {money(quote.total_amount, quote.currency)}</p>
                            <p className="text-muted-foreground">
                              Advance {money(quote.advance_amount, quote.currency)} . Final {money(quote.final_amount, quote.currency)}
                            </p>
                            {quote.estimated_duration && <p className="text-xs text-muted-foreground">Duration: {quote.estimated_duration}</p>}
                            <p className="text-xs text-muted-foreground">
                              {quote.validity_date ? `Valid until ${dateLabel(quote.validity_date)}` : 'No expiry set'}
                            </p>
                          </div>
                          <Badge variant={quote.status === 'accepted' ? 'default' : quote.status === 'expired' || quote.status === 'cancelled' || quote.status === 'rejected' ? 'destructive' : 'secondary'}>
                            {quote.status}
                          </Badge>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              
</div>
)}{activeTab === "project" && (
<div className="space-y-4">
<section className="space-y-4 border-t border-border pt-5">
                <div>
                  <h3 className="font-semibold">Project Management</h3>
                  <p className="text-sm text-muted-foreground">
                    Create and manage the delivery project after the customer accepts a quotation.
                  </p>
                </div>

                {projectQuery.isLoading ? (
                  <p className="text-sm text-muted-foreground">Loading project...</p>
                ) : projectQuery.isError ? (
                  <p className="text-sm text-destructive">Could not load project information.</p>
                ) : !projectQuery.data ? (
                  <>
                    {['quoted', 'in_progress'].includes(request.status) &&
                    (quotationsQuery.data ?? []).some(q => q.status === 'accepted') ? (
                      <div className="grid gap-3 rounded-md bg-muted/30 p-4 md:grid-cols-2">
                        <label className="space-y-1 text-sm">
                          <span className="font-medium">Project code</span>
                          <input
                            required
                            minLength={2}
                            maxLength={80}
                            value={projectCode}
                            onChange={e => setProjectCode(e.target.value)}
                            placeholder="e.g. RD-2026-001"
                            className="h-10 w-full rounded-md border border-input bg-background px-3"
                          />
                        </label>
                        <label className="space-y-1 text-sm">
                          <span className="font-medium">Start date (optional)</span>
                          <input
                            type="date"
                            value={projectStartDate}
                            onChange={e => setProjectStartDate(e.target.value)}
                            className="h-10 w-full rounded-md border border-input bg-background px-3"
                          />
                        </label>
                        <label className="space-y-1 text-sm">
                          <span className="font-medium">Target date (optional)</span>
                          <input
                            type="date"
                            value={projectTargetDate}
                            onChange={e => setProjectTargetDate(e.target.value)}
                            min={projectStartDate || undefined}
                            className="h-10 w-full rounded-md border border-input bg-background px-3"
                          />
                        </label>
                        <label className="space-y-1 text-sm md:col-span-2">
                          <span className="font-medium">Internal project notes (optional)</span>
                          <textarea
                            rows={3}
                            maxLength={10000}
                            value={projectNotes}
                            onChange={e => setProjectNotes(e.target.value)}
                            className="w-full rounded-md border border-input bg-background px-3 py-2"
                          />
                        </label>
                        <div className="md:col-span-2">
                          <Button
                            onClick={() => createProjectMutation.mutate()}
                            disabled={
                              createProjectMutation.isPending ||
                              projectCode.trim().length < 2
                            }
                          >
                            {createProjectMutation.isPending ? 'Creating project...' : 'Create project'}
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <p className="rounded-md bg-muted/30 p-3 text-sm text-muted-foreground">
                        Project creation requires a quoted or in-progress request and an accepted quotation.
                      </p>
                    )}
                  </>
                ) : (
                  <div className="space-y-4">
                    <div className="grid gap-3 rounded-md border border-border p-4 sm:grid-cols-2 lg:grid-cols-3">
                      <div>
                        <p className="text-xs text-muted-foreground">Project code</p>
                        <p className="font-medium">{projectQuery.data.project_code}</p>
                      </div>
                      <div>
                        <p className="text-xs text-muted-foreground">Project status</p>
                        <Badge variant={projectQuery.data.status === 'completed' ? 'default' : projectQuery.data.status === 'cancelled' ? 'destructive' : 'secondary'}>
                          {projectQuery.data.status.replace('_', ' ')}
                        </Badge>
                      </div>
                      <div>
                        <p className="text-xs text-muted-foreground">Start date</p>
                        <p>{projectQuery.data.start_date ? dateLabel(projectQuery.data.start_date) : 'Not set'}</p>
                      </div>
                      <div>
                        <p className="text-xs text-muted-foreground">Target date</p>
                        <p>{projectQuery.data.target_date ? dateLabel(projectQuery.data.target_date) : 'Not set'}</p>
                      </div>
                      {projectQuery.data.completed_at && (
                        <div>
                          <p className="text-xs text-muted-foreground">Completed at</p>
                          <p>{dateLabel(projectQuery.data.completed_at)}</p>
                        </div>
                      )}
                      {projectQuery.data.internal_notes && (
                        <div className="sm:col-span-2 lg:col-span-3">
                          <p className="text-xs text-muted-foreground">Internal notes</p>
                          <p className="whitespace-pre-wrap text-sm">{projectQuery.data.internal_notes}</p>
                        </div>
                      )}
                    </div>

                    <div className="space-y-3">
                      <div>
                        <h4 className="font-semibold">Project Milestones</h4>
                        <p className="text-sm text-muted-foreground">
                          Track deliverables and update each milestone as work progresses.
                        </p>
                      </div>

                      {milestonesQuery.isLoading ? (
                        <p className="text-sm text-muted-foreground">Loading milestones...</p>
                      ) : milestonesQuery.isError ? (
                        <p className="text-sm text-destructive">Could not load milestones.</p>
                      ) : (milestonesQuery.data ?? []).length === 0 ? (
                        <p className="rounded-md bg-muted/30 p-3 text-sm text-muted-foreground">
                          No milestones added to this project yet.
                        </p>
                      ) : (
                        <div className="space-y-2">
                          {[...(milestonesQuery.data ?? [])]
                            .sort((a, b) => a.sequence - b.sequence)
                            .map(milestone => (
                              <div
                                key={milestone.uuid}
                                className="flex flex-col gap-3 rounded-md border border-border p-3 sm:flex-row sm:items-center sm:justify-between"
                              >
                                <div className="min-w-0">
                                  <p className="font-medium">
                                    {milestone.sequence}. {milestone.title}
                                  </p>
                                  {milestone.description && (
                                    <p className="whitespace-pre-wrap text-sm text-muted-foreground">
                                      {milestone.description}
                                    </p>
                                  )}
                                  <p className="text-xs text-muted-foreground">
                                    Due: {milestone.due_date ? dateLabel(milestone.due_date) : 'Not set'}
                                    {milestone.completed_at ? ` . Completed ${dateLabel(milestone.completed_at)}` : ''}
                                    {milestone.deliverable_storage_key ? ' . Deliverable attached' : ''}
                                  </p>
                                </div>
                                <select
                                  aria-label={`Update status for ${milestone.title}`}
                                  value={milestone.status}
                                  disabled={updateMilestoneMutation.isPending}
                                  onChange={e => updateMilestoneMutation.mutate({
                                    uuid: milestone.uuid,
                                    status: e.target.value as RDMilestone['status'],
                                  })}
                                  className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm sm:w-44"
                                >
                                  <option value="pending">Pending</option>
                                  <option value="in_progress">In progress</option>
                                  <option value="completed">Completed</option>
                                  <option value="blocked">Blocked</option>
                                </select>
                              </div>
                            ))}
                        </div>
                      )}

                      {projectQuery.data.status !== 'completed' &&
                      projectQuery.data.status !== 'cancelled' && (
                        <div className="grid gap-3 rounded-md bg-muted/30 p-4 md:grid-cols-2">
                          <label className="space-y-1 text-sm">
                            <span className="font-medium">Milestone title</span>
                            <input
                              required
                              minLength={2}
                              maxLength={200}
                              value={milestoneTitle}
                              onChange={e => setMilestoneTitle(e.target.value)}
                              placeholder="e.g. Literature review"
                              className="h-10 w-full rounded-md border border-input bg-background px-3"
                            />
                          </label>
                          <label className="space-y-1 text-sm">
                            <span className="font-medium">Sequence</span>
                            <input
                              type="number"
                              min={1}
                              step={1}
                              required
                              value={milestoneSequence}
                              onChange={e => setMilestoneSequence(e.target.value)}
                              className="h-10 w-full rounded-md border border-input bg-background px-3"
                            />
                          </label>
                          <label className="space-y-1 text-sm">
                            <span className="font-medium">Due date (optional)</span>
                            <input
                              type="date"
                              value={milestoneDueDate}
                              onChange={e => setMilestoneDueDate(e.target.value)}
                              className="h-10 w-full rounded-md border border-input bg-background px-3"
                            />
                          </label>
                          <label className="space-y-1 text-sm md:col-span-2">
                            <span className="font-medium">Description (optional)</span>
                            <textarea
                              rows={3}
                              maxLength={10000}
                              value={milestoneDescription}
                              onChange={e => setMilestoneDescription(e.target.value)}
                              className="w-full rounded-md border border-input bg-background px-3 py-2"
                            />
                          </label>
                          <div className="md:col-span-2">
                            <Button
                              onClick={() => createMilestoneMutation.mutate()}
                              disabled={
                                createMilestoneMutation.isPending ||
                                milestoneTitle.trim().length < 2 ||
                                !Number.isInteger(Number(milestoneSequence)) ||
                                Number(milestoneSequence) < 1
                              }
                            >
                              {createMilestoneMutation.isPending ? 'Adding milestone...' : 'Add milestone'}
                            </Button>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </section>

              
</div>
)}
              {activeTab === "delivery" && (
                <div className="space-y-4">
                  <h3 className="font-semibold">Delivery &amp; Deliverable Management</h3>
                  {projectQuery.data?.uuid ? (
                    <ServiceDeliverablesManager
                      module="rd"
                      projectUuid={projectQuery.data.uuid}
          canManage={canManage}
                    />
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      Create the project in Project Workspace before managing deliverables.
                    </p>
                  )}
                </div>
              )}
<div className="grid gap-4 border-t border-border pt-4 md:grid-cols-[220px_1fr]">
                <label className="space-y-1 text-sm">
                  <span className="font-medium">Update status</span>
                  <select
                    value={nextStatus}
                    onChange={e => setNextStatus(e.target.value as Status | '')}
                    className="h-10 w-full rounded-md border border-input bg-background px-3"
                  >
                    <option value="">Select status</option>
                    {Object.entries(LABELS).map(([value, label]) => (
                      <option key={value} value={value}>{label}</option>
                    ))}
                  </select>
                  <p className="text-xs text-muted-foreground">
                    You can correct or change the status at any time, including completed or rejected requests.
                  </p>
                </label>
                <label className="space-y-1 text-sm">
                  <span className="font-medium">Admin note</span>
                  <textarea value={adminNote} onChange={e => setAdminNote(e.target.value)} rows={3} maxLength={5000} placeholder="Internal note for this request..." className="w-full rounded-md border border-input bg-background px-3 py-2" />
                </label>
                <div className="md:col-span-2">
                  <Button onClick={saveUpdate} disabled={!nextStatus || updateMutation.isPending}>
                    {updateMutation.isPending ? 'Saving...' : 'Save update'}
                  </Button>
                </div>
              </div>
              {request.admin_note && (
                <div><p className="mb-1 text-xs text-muted-foreground">Saved admin note</p><p className="whitespace-pre-wrap rounded-md bg-muted/40 p-3 text-sm">{request.admin_note}</p></div>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}







