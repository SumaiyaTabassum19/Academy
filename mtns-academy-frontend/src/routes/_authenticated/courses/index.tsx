import { createFileRoute, Link, useNavigate, useRouter } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { toast } from 'sonner';
import {
  RiAddLine,
  RiBookLine,
  RiDeleteBinLine,
  RiEditLine,
  RiSearchLine,
} from '@remixicon/react';

import { coursesQueryOptions, useDeleteCourseMutation } from '@/lib/queries';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import type { Course } from '@/types/api';

export const Route = createFileRoute('/_authenticated/courses/')({
  loader: ({ context }) => context.queryClient.ensureQueryData(coursesQueryOptions({ limit: 100 })),
  component: CoursesPage,
});

const statusConfig = {
  draft: { label: 'Draft', variant: 'secondary' as const },
  published: { label: 'Published', variant: 'default' as const },
  archived: { label: 'Archived', variant: 'outline' as const },
};

function CoursesPage() {
  const navigate = useNavigate();
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [deleteTarget, setDeleteTarget] = useState<Course | null>(null);

  const { data, isLoading } = useQuery(coursesQueryOptions({ limit: 100 }));
  const deleteMutation = useDeleteCourseMutation();

  const courses = data?.items ?? [];
  const filtered = courses.filter(
    c =>
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.category_names.some(n => n.toLowerCase().includes(search.toLowerCase())),
  );

  async function handleDelete() {
    if (!deleteTarget) return;
    try {
      await deleteMutation.mutateAsync(deleteTarget.uuid);
      toast.success(`"${deleteTarget.name}" deleted.`);
      setDeleteTarget(null);
    } catch {
      toast.error('Failed to delete course.');
    }
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <RiBookLine className="h-5 w-5 text-primary" />
          <h1 className="text-xl font-semibold text-foreground">Courses</h1>
        </div>
        <Button size="sm" asChild>
          <Link to="/courses/new">
            <RiAddLine className="h-4 w-4 mr-1.5" />
            New Course
          </Link>
        </Button>
      </div>

      {/* Search */}
      <div className="relative max-w-sm">
        <RiSearchLine className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground pointer-events-none" />
        <Input
          placeholder="Search by name or category…"
          value={search}
          onChange={e => setSearch(e.target.value)}
          className="pl-9"
        />
      </div>

      {/* Table */}
      {isLoading ? (
        <div className="py-16 text-center text-muted-foreground animate-pulse">Loading courses…</div>
      ) : filtered.length === 0 ? (
        <div className="py-16 text-center space-y-3">
          <RiBookLine className="h-10 w-10 text-muted-foreground/30 mx-auto" />
          <p className="text-muted-foreground">
            {search ? 'No courses match your search.' : 'No courses yet.'}
          </p>
          {!search && (
            <Button variant="outline" asChild>
              <Link to="/courses/new">Create your first course</Link>
            </Button>
          )}
        </div>
      ) : (
        <div className="admin-data-table overflow-x-auto rounded-2xl border border-border bg-card shadow-sm">
          <table className="w-full min-w-[760px] text-sm">
            <thead>
              <tr className="admin-table-head bg-muted/50 border-b border-border">
                <th className="h-10 px-4 text-left font-medium text-muted-foreground">Name</th>
                <th className="h-10 px-4 text-left font-medium text-muted-foreground">Categories</th>
                <th className="h-10 px-4 text-left font-medium text-muted-foreground">Status</th>
                <th className="h-10 px-4 text-left font-medium text-muted-foreground">Duration</th>
                <th className="h-10 px-4 text-right font-medium text-muted-foreground">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filtered.map(course => {
                const status = statusConfig[course.status] ?? statusConfig.draft;
                return (
                  <tr
                    key={course.uuid}
                    className="admin-table-row hover:bg-muted/30 transition-colors cursor-pointer"
                    onClick={() => router.navigate({ to: '/courses/$uuid', params: { uuid: course.uuid } })}
                  >
                    <td className="px-4 py-3">
                      <span className="font-medium text-foreground">{course.name}</span>
                      {course.slug && (
                        <span className="block text-xs text-muted-foreground mt-0.5">{course.slug}</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {course.category_names.length === 0 ? (
                        <span className="text-muted-foreground">—</span>
                      ) : (
                        <div className="flex flex-wrap gap-1">
                          {course.category_names.map(name => (
                            <Badge key={name} variant="outline" className="text-xs font-normal">
                              {name}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={status.variant} className="text-xs">
                        {status.label}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {course.duration ? `${course.duration} min` : '—'}
                    </td>
                    <td className="px-4 py-3" onClick={e => e.stopPropagation()}>
                      <div className="flex items-center justify-end gap-1">
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8"
                          title="Edit"
                          onClick={() =>
                            navigate({ to: '/courses/$uuid/edit', params: { uuid: course.uuid } })
                          }
                        >
                          <RiEditLine className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8 text-destructive hover:text-destructive"
                          title="Delete"
                          onClick={() => setDeleteTarget(course)}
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

      {/* Count */}
      {!isLoading && filtered.length > 0 && (
        <p className="text-xs text-muted-foreground">
          {filtered.length} {filtered.length === 1 ? 'course' : 'courses'}
          {search && ` matching "${search}"`}
        </p>
      )}

      {/* Delete dialog */}
      <Dialog open={!!deleteTarget} onOpenChange={open => !open && setDeleteTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete course?</DialogTitle>
            <DialogDescription>
              This will permanently delete <strong>{deleteTarget?.name}</strong>. This cannot be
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

