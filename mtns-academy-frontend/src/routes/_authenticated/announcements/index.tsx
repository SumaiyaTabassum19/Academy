import { createFileRoute, Link, useNavigate } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { toast } from 'sonner';
import {
  RiAddLine,
  RiDeleteBinLine,
  RiEditLine,
  RiMegaphoneLine,
} from '@remixicon/react';

import {
  announcementsQueryOptions,
  useDeleteAnnouncementMutation,
} from '@/lib/queries';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import type { Announcement, AnnouncementScope, AnnouncementStatus } from '@/types/api';

export const Route = createFileRoute('/_authenticated/announcements/')({
  loader: ({ context }) => context.queryClient.ensureQueryData(announcementsQueryOptions({ limit: 100 })),
  component: AnnouncementsPage,
});

const statusConfig: Record<AnnouncementStatus, { label: string; variant: 'default' | 'secondary' | 'outline' }> = {
  draft: { label: 'Draft', variant: 'secondary' },
  scheduled: { label: 'Scheduled', variant: 'outline' },
  published: { label: 'Published', variant: 'default' },
};

const scopeLabels: Record<AnnouncementScope, string> = {
  global: 'Global',
  course_only: 'Course Only',
  student_dashboard: 'Student Dashboard',
  admin_dashboard: 'Admin Dashboard',
};

function AnnouncementsPage() {
  const navigate = useNavigate();
  const [scopeFilter, setScopeFilter] = useState<AnnouncementScope | ''>('');
  const [statusFilter, setStatusFilter] = useState<AnnouncementStatus | ''>('');
  const [deleteTarget, setDeleteTarget] = useState<Announcement | null>(null);

  const queryParams = {
    limit: 100,
    ...(scopeFilter ? { scope: scopeFilter as AnnouncementScope } : {}),
    ...(statusFilter ? { status: statusFilter as AnnouncementStatus } : {}),
  };

  const { data, isLoading } = useQuery(announcementsQueryOptions(queryParams));
  const deleteMutation = useDeleteAnnouncementMutation();

  const announcements = data?.items ?? [];

  async function handleDelete() {
    if (!deleteTarget) return;
    try {
      await deleteMutation.mutateAsync(deleteTarget.uuid);
      toast.success(`"${deleteTarget.title}" deleted.`);
      setDeleteTarget(null);
    } catch {
      toast.error('Failed to delete announcement.');
    }
  }

  function formatDate(value: string | null) {
    if (!value) return '—';
    return new Date(value).toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <RiMegaphoneLine className="h-5 w-5 text-primary" />
          <h1 className="text-xl font-semibold text-foreground">Announcements</h1>
        </div>
        <Button size="sm" asChild>
          <Link to="/announcements/new">
            <RiAddLine className="h-4 w-4 mr-1.5" />
            New Announcement
          </Link>
        </Button>
      </div>

      <div className="flex items-center gap-3">
        <Select
          value={scopeFilter || 'all'}
          onValueChange={v => setScopeFilter(v === 'all' ? '' : v as AnnouncementScope)}
        >
          <SelectTrigger className="w-full sm:w-[180px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All scopes</SelectItem>
            <SelectItem value="global">Global</SelectItem>
            <SelectItem value="course_only">Course Only</SelectItem>
            <SelectItem value="student_dashboard">Student Dashboard</SelectItem>
            <SelectItem value="admin_dashboard">Admin Dashboard</SelectItem>
          </SelectContent>
        </Select>

        <Select
          value={statusFilter || 'all'}
          onValueChange={v => setStatusFilter(v === 'all' ? '' : v as AnnouncementStatus)}
        >
          <SelectTrigger className="w-full sm:w-[160px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            <SelectItem value="draft">Draft</SelectItem>
            <SelectItem value="scheduled">Scheduled</SelectItem>
            <SelectItem value="published">Published</SelectItem>
          </SelectContent>
        </Select>

        {(scopeFilter || statusFilter) && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setScopeFilter('');
              setStatusFilter('');
            }}
          >
            Clear filters
          </Button>
        )}
      </div>

      {isLoading ? (
        <div className="py-16 text-center text-muted-foreground animate-pulse">Loading announcements…</div>
      ) : announcements.length === 0 ? (
        <div className="py-16 text-center space-y-3">
          <RiMegaphoneLine className="h-10 w-10 text-muted-foreground/30 mx-auto" />
          <p className="text-muted-foreground">
            {scopeFilter || statusFilter ? 'No announcements match your filters.' : 'No announcements yet.'}
          </p>
          {!scopeFilter && !statusFilter && (
            <Button variant="outline" asChild>
              <Link to="/announcements/new">Create your first announcement</Link>
            </Button>
          )}
        </div>
      ) : (
        <div className="rounded-md border border-border overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-muted/50 border-b border-border">
                <th className="h-10 px-4 text-left font-medium text-muted-foreground">Title</th>
                <th className="h-10 px-4 text-left font-medium text-muted-foreground">Scope</th>
                <th className="h-10 px-4 text-left font-medium text-muted-foreground">Status</th>
                <th className="h-10 px-4 text-left font-medium text-muted-foreground">Published At</th>
                <th className="h-10 px-4 text-right font-medium text-muted-foreground">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {announcements.map(announcement => {
                const status = statusConfig[announcement.status] ?? statusConfig.draft;
                return (
                  <tr key={announcement.uuid} className="hover:bg-muted/30 transition-colors">
                    <td className="px-4 py-3">
                      <span className="font-medium text-foreground">{announcement.title}</span>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {scopeLabels[announcement.scope] ?? announcement.scope}
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={status.variant} className="text-xs">
                        {status.label}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {formatDate(announcement.published_at)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1">
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8"
                          title="Edit"
                          onClick={() =>
                            navigate({
                              to: '/announcements/$uuid/edit',
                              params: { uuid: announcement.uuid },
                            })
                          }
                        >
                          <RiEditLine className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8 text-destructive hover:text-destructive"
                          title="Delete"
                          onClick={() => setDeleteTarget(announcement)}
                        >
                          <RiDeleteBinLine className="h-4 w-4" />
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

      {!isLoading && announcements.length > 0 && (
        <p className="text-xs text-muted-foreground">
          {announcements.length} {announcements.length === 1 ? 'announcement' : 'announcements'}
        </p>
      )}

      <Dialog open={!!deleteTarget} onOpenChange={open => !open && setDeleteTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete announcement?</DialogTitle>
            <DialogDescription>
              This will permanently delete <strong>{deleteTarget?.title}</strong>. This cannot be
              undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteTarget(null)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDelete}
              disabled={deleteMutation.isPending}
            >
              {deleteMutation.isPending ? 'Deleting…' : 'Delete'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}



