"use client";

import { useEffect, useState } from "react";

type Deliverable = {
  uuid: string;
  title: string;
  description?: string | null;
};

export default function ITDeliveryClient({ token }: { token: string }) {
  const [request, setRequest] = useState<{ project_title?: string | null } | null>(null);
  const [items, setItems] = useState<Deliverable[]>([]);
  const [loginRequired, setLoginRequired] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const trackingResponse = await fetch(
          `/api/it-services/delivery-tracking/${encodeURIComponent(token)}`,
          { cache: "no-store" }
        );
        const trackingBody = await trackingResponse.json();
        if (!trackingResponse.ok) throw new Error(trackingBody.detail || "Invalid or expired delivery link.");

        const trackingData = trackingBody.data ?? trackingBody;
        const req = trackingData.request;
        if (!req?.uuid) throw new Error("Service request could not be found.");
        if (cancelled) return;
        setRequest(req);

        const listResponse = await fetch(
          `/api/it-services/requests/${encodeURIComponent(req.uuid)}/deliverables`,
          { credentials: "same-origin", cache: "no-store" }
        );

        if (listResponse.status === 401 || listResponse.status === 403) {
          if (!cancelled) setLoginRequired(true);
          return;
        }
        if (!listResponse.ok) {
          const errorText = await listResponse.text();
          let detail = errorText;

          try {
            const errorBody = JSON.parse(errorText);
            detail = errorBody.detail || errorBody.message || errorText;
          } catch {}

          throw new Error(
            `Deliverables API failed (${listResponse.status}): ${detail || listResponse.statusText}`
          );
        }

        const listBody = await listResponse.json();
        const listData = listBody.data ?? listBody;
        if (!cancelled) setItems(listData.items ?? listData ?? []);
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Unable to load delivery information.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    if (token) load();
    else {
      setError("Delivery tracking token is missing.");
      setLoading(false);
    }

    return () => { cancelled = true; };
  }, [token]);

  return (
    <main className="mx-auto max-w-4xl px-4 py-12">
      <h1 className="text-2xl font-bold">Your IT Service Deliverables</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Sign in with the account used to submit your IT service request to access your files.
      </p>

      {loading && <p className="mt-6">Loading your delivery information...</p>}
      {!loading && error && <p className="mt-6 text-destructive">{error}</p>}

      {!loading && request && (
        <section className="mt-6 rounded-xl border p-5">
          <h2 className="text-lg font-semibold">
            {request.project_title || "Your IT Service Request"}
          </h2>

          {loginRequired ? (
            <p className="mt-4">
              Please <a className="underline font-semibold" href="/login">sign in</a> with your registered account to view and download your deliverables.
            </p>
          ) : items.length ? (
            <div className="mt-4 space-y-4">
              {items.map((item) => (
                <div key={item.uuid} className="rounded-lg border p-4">
                  <h3 className="font-semibold">{item.title}</h3>
                  {item.description && <p className="mt-1 text-sm text-muted-foreground">{item.description}</p>}
                  <p className="mt-2 text-sm">Ready for delivery</p>
                  <a
                    className="mt-3 inline-block rounded-md bg-primary px-4 py-2 text-primary-foreground"
                    href={`/api/it-services/deliverables/${encodeURIComponent(item.uuid)}/download`}
                  >
                    Download
                  </a>
                </div>
              ))}
            </div>
          ) : !error ? (
            <p className="mt-4 text-sm text-muted-foreground">
              No deliverables are currently available for this request.
            </p>
          ) : null}
        </section>
      )}
    </main>
  );
}

