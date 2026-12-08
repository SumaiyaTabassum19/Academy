import { createFileRoute, Link, useNavigate } from '@tanstack/react-router';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useState } from 'react';
import { toast } from 'sonner';
import { RiArrowLeftLine } from '@remixicon/react';

import { useCreateAnnouncementMutation } from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Alert, AlertDescription } from '@/components/ui/alert';

export const Route = createFileRoute('/_authenticated/announcements/new')({
  component: NewAnnouncementPage,
});

const schema = z.object({
  title: z.string().min(1, 'Title is required').max(300),
  body: z.string().min(1, 'Body is required'),
  scope: z.enum(['global', 'course_only', 'student_dashboard', 'admin_dashboard']),
  course_id: z.number().int().positive().optional().nullable(),
  publish_at: z.string().optional().nullable(),
});

type FormData = z.infer<typeof schema>;

function NewAnnouncementPage() {
  const navigate = useNavigate();
  const [rootError, setRootError] = useState('');

  const createAnnouncement = useCreateAnnouncementMutation();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      title: '',
      body: '',
      scope: 'global',
      course_id: null,
      publish_at: null,
    },
  });

  const selectedScope = watch('scope');

  async function onSubmit(values: FormData) {
    setRootError('');
    try {
      await createAnnouncement.mutateAsync({
        title: values.title,
        body: values.body,
        scope: values.scope,
        course_id: values.course_id ?? null,
        publish_at: values.publish_at || null,
      });
      toast.success('Announcement created');
      await navigate({ to: '/announcements' });
    } catch (err) {
      setRootError(getApiErrorMessage(err));
    }
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 max-w-3xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <Button variant="ghost" size="icon" className="h-8 w-8 shrink-0" asChild>
          <Link to="/announcements">
            <RiArrowLeftLine className="h-4 w-4" />
          </Link>
        </Button>
        <h1 className="text-xl font-semibold text-foreground">New Announcement</h1>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Create an announcement</CardTitle>
          <CardDescription>Fill in the details below to create a new announcement.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-5">
            {rootError && (
              <Alert variant="destructive">
                <AlertDescription>{rootError}</AlertDescription>
              </Alert>
            )}

            <div className="space-y-1.5">
              <Label htmlFor="title">Title</Label>
              <Input
                id="title"
                placeholder="e.g. New course available"
                aria-invalid={!!errors.title}
                {...register('title')}
              />
              {errors.title && <p className="text-sm text-destructive">{errors.title.message}</p>}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="body">Body</Label>
              <Textarea
                id="body"
                placeholder="Announcement content…"
                rows={5}
                aria-invalid={!!errors.body}
                {...register('body')}
              />
              {errors.body && <p className="text-sm text-destructive">{errors.body.message}</p>}
            </div>

            <div className="space-y-1.5">
              <Label>Scope</Label>
              <Select
                value={selectedScope}
                onValueChange={v => setValue('scope', v as FormData['scope'], { shouldValidate: true })}
              >
                <SelectTrigger aria-invalid={!!errors.scope}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="global">Global</SelectItem>
                  <SelectItem value="course_only">Course Only</SelectItem>
                  <SelectItem value="student_dashboard">Student Dashboard</SelectItem>
                  <SelectItem value="admin_dashboard">Admin Dashboard</SelectItem>
                </SelectContent>
              </Select>
              {errors.scope && <p className="text-sm text-destructive">{errors.scope.message}</p>}
            </div>

            {selectedScope === 'course_only' && (
              <div className="space-y-1.5">
                <Label htmlFor="course_id">Course ID</Label>
                <Input
                  id="course_id"
                  type="number"
                  min="1"
                  placeholder="e.g. 42"
                  aria-invalid={!!errors.course_id}
                  onChange={e => {
                    const val = e.target.value;
                    setValue('course_id', val ? parseInt(val, 10) : null, { shouldValidate: true });
                  }}
                />
                {errors.course_id && (
                  <p className="text-sm text-destructive">{errors.course_id.message}</p>
                )}
              </div>
            )}

            <div className="space-y-1.5">
              <Label htmlFor="publish_at">Schedule publish (optional)</Label>
              <Input
                id="publish_at"
                type="datetime-local"
                {...register('publish_at')}
              />
              <p className="text-xs text-muted-foreground">
                Leave empty to save as draft. Set a date/time to schedule publishing.
              </p>
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <Button type="button" variant="outline" asChild>
                <Link to="/announcements">Cancel</Link>
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting ? 'Creating…' : 'Create'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

