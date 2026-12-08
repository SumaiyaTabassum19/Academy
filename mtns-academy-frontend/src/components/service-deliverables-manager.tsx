import { useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, getApiErrorMessage } from "@/lib/api";

type Module = "it" | "rd";
type Version = {
  uuid: string;
  version_number: number;
  title: string;
  original_filename?: string | null;
  file_size?: number | null;
  status: string;
  change_note?: string | null;
  review_note?: string | null;
  created_at?: string | null;
  has_file: boolean;
  has_document_content: boolean;
};
type Deliverable = {
  uuid: string;
  title: string;
  description?: string | null;
  status: string;
  ready_for_delivery: boolean;
  checklist: Record<string, unknown>;
  versions: Version[];
};
type Props = { module: Module; projectUuid: string; canManage: boolean };

const labels: Record<string, string> = {
  draft: "Draft",
  under_review: "Under Review",
  revision_required: "Revision Required",
  approved: "Approved",
  submitted: "Submitted",
};

function printDocument(title: string, content: string) {
  const safeTitle = title.replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!,
  );
  const safeContent = content.replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!,
  );
  const printWindow = window.open("", "_blank", "width=900,height=700");
  if (!printWindow) {
    alert("Please allow pop-ups to export the document as PDF.");
    return;
  }
  printWindow.document.write(
    `<!doctype html><html><head><title>${safeTitle}</title>
    <style>
      body{font-family:Arial,sans-serif;max-width:850px;margin:40px auto;line-height:1.65;color:#222}
      h1{font-size:24px;border-bottom:1px solid #ddd;padding-bottom:12px}
      pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.7 Arial,sans-serif}
      @media print{body{margin:15mm}}
    </style></head><body><h1>${safeTitle}</h1><pre>${safeContent}</pre>
    <script>window.onload=()=>window.print()</script></body></html>`,
  );
  printWindow.document.close();
}

export function ServiceDeliverablesManager({ module, projectUuid, canManage }: Props) {
  const queryClient = useQueryClient();
  const prefix = module === "it" ? "/it-services" : "/rd-services";
  const queryKey = ["service-deliverables", module, projectUuid];

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [content, setContent] = useState("");
  const [changeNote, setChangeNote] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [reviewNote, setReviewNote] = useState("");

  const deliverablesQuery = useQuery({
    queryKey,
    queryFn: async () => {
      const response = await api.get(
        `${prefix}/projects/${projectUuid}/deliverables`,
      );
      return (response.data?.items ?? []) as Deliverable[];
    },
    enabled: Boolean(projectUuid),
  });

  const templatesQuery = useQuery({
    queryKey: ["service-deliverable-templates", module],
    queryFn: async () => {
      const response = await api.get(`${prefix}/deliverable-templates`);
      return response.data?.templates ?? [];
    },
  });

  const refresh = () =>
    queryClient.invalidateQueries({ queryKey });

  const createMutation = useMutation({
    mutationFn: async () => {
      const data = new FormData();
      data.append("title", title.trim());
      data.append("description", description);
      data.append("content_markdown", content);
      data.append("change_note", changeNote);
      data.append("checklist", JSON.stringify({}));
      if (file) data.append("upload", file);
      return api.post(
        `${prefix}/projects/${projectUuid}/deliverables`,
        data,
      );
    },
    onSuccess: () => {
      setTitle("");
      setDescription("");
      setContent("");
      setChangeNote("");
      setFile(null);
      void refresh();
    },
  });

  const versionMutation = useMutation({
    mutationFn: async (id: string) => {
      const data = new FormData();
      data.append("title", title.trim());
      data.append("content_markdown", content);
      data.append("change_note", changeNote);
      if (file) data.append("upload", file);
      return api.post(`${prefix}/deliverables/${id}/versions`, data);
    },
    onSuccess: () => {
      setTitle("");
      setContent("");
      setChangeNote("");
      setFile(null);
      void refresh();
    },
  });

  const reviewMutation = useMutation({
    mutationFn: async ({
      id,
      action,
    }: {
      id: string;
      action: string;
    }) => {
      const data = new FormData();
      data.append("action", action);
      data.append("note", reviewNote);
      return api.patch(`${prefix}/deliverables/${id}/review`, data);
    },
    onSuccess: () => {
      setReviewNote("");
      void refresh();
    },
  });

  const readyMutation = useMutation({
    mutationFn: async ({
      id,
      ready,
    }: {
      id: string;
      ready: boolean;
    }) => {
      const data = new FormData();
      data.append("ready", String(ready));
      return api.patch(`${prefix}/deliverables/${id}/ready`, data);
    },
    onSuccess: refresh,
  });

  const selected = useMemo(
    () => deliverablesQuery.data?.find((item) => item.uuid === selectedId) ?? null,
    [deliverablesQuery.data, selectedId],
  );

  const busy =
    createMutation.isPending ||
    versionMutation.isPending ||
    reviewMutation.isPending ||
    readyMutation.isPending;

  async function downloadFile(id: string, version: Version) {
    try {
      const response = await api.get(`${prefix}/deliverables/${id}/download`, {
        responseType: "blob",
      });
      const url = URL.createObjectURL(response.data);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = version.original_filename || "deliverable";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      alert(getApiErrorMessage(error));
    }
  }

  return (
    <section className="mt-6 space-y-5 rounded-xl border border-border bg-card p-5">
      <div>
        <h3 className="text-lg font-semibold">Deliverables Management</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          Create documents, upload files, manage versions and review delivery.
        </p>
      </div>

      <div className={canManage ? "grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]" : "block"}>
        {canManage && (
              <div className="space-y-3">
          <h4 className="font-semibold">Create a deliverable</h4>
          <input
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            placeholder="Deliverable title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
          />
          <textarea
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            placeholder="Description"
            rows={2}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
          <textarea
            className="min-h-48 w-full rounded-md border border-input bg-background px-3 py-3 font-mono text-sm"
            placeholder="Write your document here (Markdown supported)..."
            value={content}
            onChange={(event) => setContent(event.target.value)}
          />
          <div className="space-y-2">
            <input
              ref={fileInputRef}
              id="service-deliverable-file"
              className="sr-only"
              type="file"
              accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,.zip,.png,.jpg,.jpeg,.webp,.txt,.md,.py,.js,.jsx,.ts,.tsx,.html,.css,.json,.sql,.xml,.yaml,.yml,.ppt,.pptx"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="rounded-md border border-border px-3 py-2 text-sm"
            >
              Choose File
            </button>
            <span className="ml-2 text-sm text-muted-foreground">
              {file ? file.name : "No file selected"}
            </span>
          </div>
          <input
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            placeholder="Version/change note"
            value={changeNote}
            onChange={(event) => setChangeNote(event.target.value)}
          />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy || !title.trim() || (!content.trim() && !file)}
              onClick={() => createMutation.mutate()}
              className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
            >
              Create deliverable
            </button>
            <button
              type="button"
              disabled={!title.trim() || !content.trim()}
              onClick={() => printDocument(title, content)}
              className="rounded-md border border-border px-4 py-2 text-sm"
            >
              Export document PDF
            </button>
          </div>
          {createMutation.isError && (
            <p className="text-sm text-destructive">
              {getApiErrorMessage(createMutation.error)}
            </p>
          )}
        </div>

                      )}
<div className="space-y-3">
          <h4 className="font-semibold">Deliverables and versions</h4>
          {deliverablesQuery.isLoading && (
            <p className="text-sm text-muted-foreground">Loading deliverables...</p>
          )}
          {deliverablesQuery.isError && (
            <p className="text-sm text-destructive">
              {getApiErrorMessage(deliverablesQuery.error)}
            </p>
          )}
          {!deliverablesQuery.isLoading &&
            !deliverablesQuery.data?.length && (
              <p className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">
                No deliverables created yet.
              </p>
            )}

          <div className="space-y-2">
            {deliverablesQuery.data?.map((item) => (
              <button
                type="button"
                key={item.uuid}
                onClick={() => {
                  setSelectedId(item.uuid);
                  setTitle(item.title);
                }}
                className={`w-full rounded-lg border p-3 text-left ${
                  selectedId === item.uuid
                    ? "border-primary bg-primary/5"
                    : "border-border"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium">{item.title}</span>
                  <span className="rounded-full bg-muted px-2 py-1 text-xs">
                    {labels[item.status] ?? item.status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {item.versions.length} version(s)
                  {item.ready_for_delivery ? " · Ready for delivery" : ""}
                </p>
              </button>
            ))}
          </div>

          {selected && (
            <div className="space-y-3 rounded-lg border border-border p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h5 className="font-semibold">{selected.title}</h5>
                <span className="text-xs text-muted-foreground">
                  {labels[selected.status] ?? selected.status}
                </span>
              </div>

              {canManage && (<>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy || (!content.trim() && !file) || !title.trim()}
                  onClick={() => versionMutation.mutate(selected.uuid)}
                  className="rounded-md border border-border px-3 py-2 text-xs"
                >
                  Save as new version
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() =>
                    reviewMutation.mutate({
                      id: selected.uuid,
                      action: "submitted_for_review",
                    })
                  }
                  className="rounded-md border border-border px-3 py-2 text-xs"
                >
                  Submit for review
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() =>
                    reviewMutation.mutate({
                      id: selected.uuid,
                      action: "revision_required",
                    })
                  }
                  className="rounded-md border border-border px-3 py-2 text-xs"
                >
                  Request revision
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() =>
                    reviewMutation.mutate({
                      id: selected.uuid,
                      action: "approved",
                    })
                  }
                  className="rounded-md border border-border px-3 py-2 text-xs"
                >
                  Approve
                </button>
                <button
                  type="button"
                  disabled={busy || !["approved", "submitted"].includes(selected.status)}
                  onClick={() =>
                    readyMutation.mutate({
                      id: selected.uuid,
                      ready: !selected.ready_for_delivery,
                    })
                  }
                  className="rounded-md bg-primary px-3 py-2 text-xs text-primary-foreground disabled:opacity-50"
                >
                  {selected.ready_for_delivery ? "Revoke ready status" : "Ready for delivery"}
                </button>
              </div>

              <input
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                placeholder="Review note"
                value={reviewNote}
                onChange={(event) => setReviewNote(event.target.value)}
              />

                            </>)}
              <div className="space-y-2">
                <h6 className="text-sm font-semibold">Immutable version history</h6>
                {selected.versions.map((version) => (
                  <div
                    key={version.uuid}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-muted/50 p-2 text-sm"
                  >
                    <div>
                      <p className="font-medium">
                        v{version.version_number} · {version.title}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {version.original_filename || "Document content"}
                        {version.change_note ? ` · ${version.change_note}` : ""}
                        {" · "}
                        {labels[version.status] ?? version.status}
                      </p>
                    </div>
                    {version.has_file && (
                      <button
                        type="button"
                        disabled={!selected.ready_for_delivery || !["approved", "submitted"].includes(version.status)}
                        onClick={() => downloadFile(selected.uuid, version)}
                        className="rounded-md border border-border px-2 py-1 text-xs disabled:opacity-40"
                      >
                        Download
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {templatesQuery.data?.length > 0 && (
        <details className="rounded-lg border border-border p-3">
          <summary className="cursor-pointer text-sm font-medium">
            Service delivery templates and checklists
          </summary>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            {templatesQuery.data.map((template: {
              key: string;
              title: string;
              items: string[];
            }) => (
              <div key={template.key} className="rounded-md bg-muted/50 p-3">
                <p className="text-sm font-semibold">{template.title}</p>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                  {template.items.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
            ))}
          </div>
        </details>
      )}
      {(versionMutation.isError || reviewMutation.isError || readyMutation.isError) && (
        <p className="text-sm text-destructive">
          {getApiErrorMessage(
            versionMutation.error || reviewMutation.error || readyMutation.error,
          )}
        </p>
      )}
    </section>
  );
}
