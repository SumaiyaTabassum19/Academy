import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

type CatalogItem = {
  uuid: string;
  slug: string;
  title: string;
  short_title: string;
  category: string;
  summary: string;
  description: string;
  ideal_for: string[];
  deliverables: string[];
  technologies: string[];
  price: number | string | null;
  image_url: string | null;
  is_available: boolean;
  sort_order: number;
};

type CatalogForm = {
  slug: string;
  title: string;
  short_title: string;
  category: string;
  summary: string;
  description: string;
  ideal_for: string;
  deliverables: string;
  technologies: string;
  price: string;
  image_url: string;
  is_available: boolean;
  sort_order: string;
};

const emptyForm: CatalogForm = {
  slug: "",
  title: "",
  short_title: "",
  category: "",
  summary: "",
  description: "",
  ideal_for: "",
  deliverables: "",
  technologies: "",
  price: "",
  image_url: "",
  is_available: true,
  sort_order: "0",
};

function lines(value: string): string[] {
  return value.split(/\r?\n/).map(v => v.trim()).filter(Boolean);
}

function toForm(item: CatalogItem): CatalogForm {
  return {
    slug: item.slug,
    title: item.title,
    short_title: item.short_title,
    category: item.category,
    summary: item.summary,
    description: item.description,
    ideal_for: (item.ideal_for ?? []).join("\n"),
    deliverables: (item.deliverables ?? []).join("\n"),
    technologies: (item.technologies ?? []).join("\n"),
    price: item.price == null ? "" : String(item.price),
    image_url: item.image_url ?? "",
    is_available: item.is_available,
    sort_order: String(item.sort_order ?? 0),
  };
}

export function ServiceCatalogManager({
  kind,
  title,
}: {
  kind: "it-services" | "rd-services";
  title: string;
}) {
  const queryClient = useQueryClient();
  const endpoint = `/${kind}/catalog`;
  const queryKey = ["service-catalog", kind];

  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState<string | null>(null);
  const [form, setForm] = useState<CatalogForm>(emptyForm);
  const [formOpen, setFormOpen] = useState(false);
  const [uploading, setUploading] = useState(false);

  const { data: items = [], isLoading, isError, error } = useQuery({
    queryKey,
    queryFn: async () => {
      const response = await api.get<{ data: { items: CatalogItem[] } }>(endpoint);
      return response.data.data.items ?? [];
    },
  });

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return items;
    return items.filter(item =>
      [item.title, item.short_title, item.slug, item.category]
        .some(value => value?.toLowerCase().includes(term)),
    );
  }, [items, search]);

  const saveMutation = useMutation({
    mutationFn: async () => {
      const payload = {
        ...form,
        price: form.price.trim() === "" ? null : Number(form.price),
        sort_order: Number(form.sort_order || 0),
        ideal_for: lines(form.ideal_for),
        deliverables: lines(form.deliverables),
        technologies: lines(form.technologies),
        image_url: form.image_url.trim() || null,
      };

      if (payload.price !== null && (!Number.isFinite(payload.price) || payload.price < 0)) {
        throw new Error("Enter a valid non-negative price.");
      }

      if (editing) {
        return api.patch(`${endpoint}/${editing}`, payload);
      }
      return api.post(endpoint, payload);
    },
    onSuccess: async () => {
      toast.success(editing ? "Service updated successfully." : "Service created successfully.");
      setForm(emptyForm);
      setEditing(null);
      setFormOpen(false);
      await queryClient.invalidateQueries({ queryKey });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const deleteMutation = useMutation({
    mutationFn: (uuid: string) => api.delete(`${endpoint}/${uuid}`),
    onSuccess: async () => {
      toast.success("Service deleted.");
      await queryClient.invalidateQueries({ queryKey });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const availabilityMutation = useMutation({
    mutationFn: ({ uuid, is_available }: { uuid: string; is_available: boolean }) =>
      api.patch(`${endpoint}/${uuid}`, { is_available }),
    onSuccess: async () => {
      toast.success("Availability updated.");
      await queryClient.invalidateQueries({ queryKey });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  function startCreate() {
    setEditing(null);
    setForm(emptyForm);
    setFormOpen(true);
  }

  function startEdit(item: CatalogItem) {
    setEditing(item.uuid);
    setForm(toForm(item));
    setFormOpen(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function update<K extends keyof CatalogForm>(key: K, value: CatalogForm[K]) {
    setForm(previous => ({ ...previous, [key]: value }));
  }

  async function uploadImage(file?: File) {
    if (!file) return;
    const allowed = ["image/jpeg", "image/png", "image/webp"];
    if (!allowed.includes(file.type)) {
      toast.error("Only JPG, PNG and WebP images are allowed.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      toast.error("Image size must not exceed 5 MB.");
      return;
    }

    const body = new FormData();
    body.append("file", file);
    setUploading(true);
    try {
      const response = await api.post<{ data: { image_url: string } }>(
        `${endpoint}/image`,
        body,
      );
      update("image_url", response.data.data.image_url);
      toast.success("Image uploaded.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="space-y-6 px-4 py-5 sm:px-8 sm:py-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-foreground">{title}</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage public service listings, pricing, images and availability.
          </p>
        </div>
        <Button onClick={startCreate}>Add Service</Button>
      </div>

      {formOpen && (
        <Card>
          <CardHeader>
            <CardTitle>{editing ? "Edit Service" : "Create Service"}</CardTitle>
            <CardDescription>
              List fields accept one item per line. Leave price empty for quotation-based pricing.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form
              className="space-y-4"
              onSubmit={event => {
                event.preventDefault();
                saveMutation.mutate();
              }}
            >
              <div className="grid gap-4 sm:grid-cols-2">
                {([
                  ["title", "Service Name"],
                  ["short_title", "Short Title"],
                  ["slug", "URL Slug"],
                  ["category", "Category"],
                ] as const).map(([key, label]) => (
                  <div className="space-y-1.5" key={key}>
                    <Label htmlFor={key}>{label}</Label>
                    <Input
                      id={key}
                      required
                      value={form[key]}
                      onChange={event => update(key, event.target.value)}
                    />
                  </div>
                ))}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="summary">Summary</Label>
                <Textarea id="summary" required rows={2} value={form.summary}
                  onChange={event => update("summary", event.target.value)} />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="description">Description</Label>
                <Textarea id="description" required rows={5} value={form.description}
                  onChange={event => update("description", event.target.value)} />
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                {([
                  ["ideal_for", "Ideal For"],
                  ["deliverables", "Deliverables"],
                  ["technologies", "Technologies"],
                ] as const).map(([key, label]) => (
                  <div className="space-y-1.5" key={key}>
                    <Label htmlFor={key}>{label} (one per line)</Label>
                    <Textarea id={key} rows={5} value={form[key]}
                      onChange={event => update(key, event.target.value)} />
                  </div>
                ))}
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div className="space-y-1.5">
                  <Label htmlFor="price">Price (BDT)</Label>
                  <Input id="price" type="number" min="0" step="0.01"
                    placeholder="Leave empty for quotation"
                    value={form.price}
                    onChange={event => update("price", event.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="sort_order">Display Order</Label>
                  <Input id="sort_order" type="number" min="0"
                    value={form.sort_order}
                    onChange={event => update("sort_order", event.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="image">Service Image</Label>
                  <Input id="image" type="file" accept="image/jpeg,image/png,image/webp"
                    disabled={uploading}
                    onChange={event => {
                      void uploadImage(event.target.files?.[0]);
                      event.target.value = "";
                    }} />
                  {uploading && <p className="text-xs text-muted-foreground">Uploading image...</p>}
                </div>
              </div>

              {form.image_url && (
                <div className="space-y-2">
                  <img src={form.image_url} alt="Service preview"
                    className="h-32 w-48 rounded-lg border object-cover" />
                  <Input value={form.image_url}
                    onChange={event => update("image_url", event.target.value)}
                    aria-label="Image URL" />
                </div>
              )}

              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={form.is_available}
                  onChange={event => update("is_available", event.target.checked)} />
                Available on public website
              </label>

              <div className="flex flex-wrap justify-end gap-2">
                <Button type="button" variant="outline"
                  onClick={() => { setFormOpen(false); setEditing(null); setForm(emptyForm); }}>
                  Cancel
                </Button>
                <Button type="submit" disabled={saveMutation.isPending || uploading}>
                  {saveMutation.isPending ? "Saving..." : editing ? "Save Changes" : "Create Service"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <div className="max-w-sm">
        <Input placeholder="Search by name, slug or category..."
          value={search} onChange={event => setSearch(event.target.value)} />
      </div>

      {isLoading ? (
        <p className="py-12 text-center text-muted-foreground">Loading catalog...</p>
      ) : isError ? (
        <Card><CardContent className="py-8 text-center text-destructive">
          {getApiErrorMessage(error)}
        </CardContent></Card>
      ) : filtered.length === 0 ? (
        <Card><CardContent className="py-12 text-center text-muted-foreground">
          No services found.
        </CardContent></Card>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-border bg-card">
          <table className="w-full min-w-[850px] text-sm">
            <thead className="bg-muted/50">
              <tr className="border-b text-left">
                <th className="p-3">Service</th>
                <th className="p-3">Category</th>
                <th className="p-3">Price</th>
                <th className="p-3">Order</th>
                <th className="p-3">Availability</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filtered.map(item => (
                <tr key={item.uuid} className="hover:bg-muted/30">
                  <td className="p-3">
                    <div className="flex items-center gap-3">
                      {item.image_url ? (
                        <img src={item.image_url} alt="" className="h-11 w-14 rounded object-cover" />
                      ) : (
                        <div className="h-11 w-14 rounded bg-muted" />
                      )}
                      <div>
                        <p className="font-medium">{item.title}</p>
                        <p className="text-xs text-muted-foreground">{item.slug}</p>
                      </div>
                    </div>
                  </td>
                  <td className="p-3">{item.category}</td>
                  <td className="p-3">{item.price == null ? "Quotation" : `৳${item.price}`}</td>
                  <td className="p-3">{item.sort_order}</td>
                  <td className="p-3">
                    <button type="button"
                      disabled={availabilityMutation.isPending}
                      onClick={() => availabilityMutation.mutate({
                        uuid: item.uuid,
                        is_available: !item.is_available,
                      })}
                      className={item.is_available
                        ? "rounded-full bg-emerald-100 px-3 py-1 text-xs font-medium text-emerald-800"
                        : "rounded-full bg-muted px-3 py-1 text-xs font-medium text-muted-foreground"}>
                      {item.is_available ? "Available" : "Unavailable"}
                    </button>
                  </td>
                  <td className="p-3">
                    <div className="flex justify-end gap-2">
                      <Button size="sm" variant="outline" onClick={() => startEdit(item)}>
                        Edit
                      </Button>
                      <Button size="sm" variant="destructive"
                        disabled={deleteMutation.isPending}
                        onClick={() => {
                          if (window.confirm(`Permanently delete "${item.title}"?`)) {
                            deleteMutation.mutate(item.uuid);
                          }
                        }}>
                        Delete
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className="text-xs text-muted-foreground">
        Showing {filtered.length} of {items.length} services.
      </p>
    </div>
  );
}