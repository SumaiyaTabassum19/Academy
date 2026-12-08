import { createFileRoute, Link, useNavigate } from '@tanstack/react-router';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import { RiArrowLeftLine } from '@remixicon/react';

import {
  courseCategoriesQueryOptions,
  courseQueryOptions,
  useCreateCategoryMutation,
  useUpdateCourseMutation,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import type { CurriculumModule } from '@/types/api';
import { CategoryMultiSelect } from '@/components/category-multi-select';
import { CurriculumEditor } from '@/components/curriculum-editor';
import { CourseImageUpload } from '@/components/course-image-upload';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';

export const Route = createFileRoute('/_authenticated/courses/$uuid_/edit')({
  loader: async ({ context, params }) => {
    await Promise.all([
      context.queryClient.ensureQueryData(courseQueryOptions(params.uuid)),
      context.queryClient.ensureQueryData(courseCategoriesQueryOptions()),
    ]);
  },
  component: EditCoursePage,
});

const schema = z.object({
  name: z.string().min(1, 'Name is required').max(300),
  category_ids: z.array(z.number().int().positive()).min(1, 'Select at least one category'),
  description: z.string().max(5000).optional(),
  demo_video_url: z.string().url('Enter a valid URL').max(500).optional().or(z.literal('')),
  duration: z.coerce.number().int().nonnegative().optional(),
  is_published: z.boolean().default(false),
  status: z.enum(['draft', 'published', 'archived']),
  level: z.string().max(100).optional(),
  start_date: z.string().max(100).optional(),
  certificate: z.boolean().default(false),
  audience: z.string().optional(),
  learning_outcomes: z.string().optional(),
  materials_included: z.string().optional(),
  features: z.string().optional(),
});

type FormInput = z.input<typeof schema>;
type FormData = z.output<typeof schema>;

function cleanOptional(value?: string) {
  const cleaned = value?.trim();
  return cleaned || undefined;
}

function parseLines(value?: string) {
  return (value ?? '')
    .split(/\\r?\\n/)
    .map(item => item.trim())
    .filter(Boolean);
}

function readCourseDetails(meta: Record<string, unknown> | null | undefined) {
  const raw = meta?.course_details;
  const details =
    raw && typeof raw === 'object' && !Array.isArray(raw)
      ? (raw as Record<string, unknown>)
      : {};

  const readText = (value: unknown) => typeof value === 'string' ? value : '';
  const readList = (value: unknown) =>
    Array.isArray(value)
      ? value.filter((item): item is string => typeof item === 'string').join('\\n')
      : '';

  return {
    image_url: readText(details.image_url),
    level: readText(details.level),
    start_date: readText(details.start_date),
    certificate: typeof details.certificate === 'boolean' ? details.certificate : false,
    audience: readList(details.audience),
    learning_outcomes: readList(details.learning_outcomes),
    materials_included: readList(details.materials_included),
    features: readList(details.features),
  };
}

const categorySchema = z.object({
  name: z.string().min(1, 'Name is required').max(200),
  description: z.string().max(1000).optional(),
});

type CategoryFormData = z.infer<typeof categorySchema>;

function EditCoursePage() {
  const { uuid } = Route.useParams();
  const navigate = useNavigate();
  const [categoryDialogOpen, setCategoryDialogOpen] = useState(false);
  const [rootError, setRootError] = useState('');
  const [curriculum, setCurriculum] = useState<CurriculumModule[]>([]);
  const [imageUrl, setImageUrl] = useState('');
  const [imageDirty, setImageDirty] = useState(false);

  const { data: course, isLoading: courseLoading } = useQuery(courseQueryOptions(uuid));
  const { data: categoriesData } = useQuery(courseCategoriesQueryOptions());
  const categories = categoriesData?.items ?? [];

  const updateCourse = useUpdateCourseMutation(uuid);
  const createCategory = useCreateCategoryMutation();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    reset,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<FormInput, unknown, FormData>({
    resolver: zodResolver(schema),
    defaultValues: { category_ids: [] },
  });

  const {
    register: registerCat,
    handleSubmit: handleSubmitCat,
    reset: resetCat,
    formState: { errors: catErrors, isSubmitting: catSubmitting },
  } = useForm<CategoryFormData>({ resolver: zodResolver(categorySchema) });

  useEffect(() => {
    if (course) {
      reset({
        name: course.name,
        category_ids: course.category_ids ?? [],
        description: course.description ?? '',
        demo_video_url: course.demo_video_url ?? '',
        duration: course.duration ?? undefined,
        is_published: course.is_published,
        status: course.status,
        ...readCourseDetails(course.meta),
      });
      setCurriculum(course.curriculum ?? []);
      setImageUrl(readCourseDetails(course.meta).image_url);
      setImageDirty(false);
    }
  }, [course, reset]);

  const selectedIds = watch('category_ids') ?? [];
  const selectedStatus = watch('status');

  async function onSubmit(values: FormData) {
    setRootError('');
    try {
      const updated = await updateCourse.mutateAsync({
        name: values.name,
        category_ids: values.category_ids,
        description: values.description || undefined,
        demo_video_url: values.demo_video_url || undefined,
        duration: values.duration || undefined,
        is_published: values.is_published,
        status: values.status,
        curriculum: curriculum.length > 0 ? curriculum : [],
        meta: {
          ...(course?.meta ?? {}),
          course_details: {
            image_url: imageUrl || null,
            level: cleanOptional(values.level),
            start_date: cleanOptional(values.start_date),
            certificate: values.certificate,
            audience: parseLines(values.audience),
            learning_outcomes: parseLines(values.learning_outcomes),
            materials_included: parseLines(values.materials_included),
            features: parseLines(values.features),
          },
        },
      });
      toast.success(`"${updated.name}" updated.`);
      await navigate({ to: '/courses' });
    } catch (err) {
      setRootError(getApiErrorMessage(err));
    }
  }

  async function onCreateCategory(values: CategoryFormData) {
    try {
      const category = await createCategory.mutateAsync({
        name: values.name,
        description: values.description || undefined,
      });
      toast.success(`Category "${category.name}" created!`);
      if (category.id != null) {
        setValue('category_ids', [...selectedIds, category.id], { shouldValidate: true, shouldDirty: true });
      }
      resetCat();
      setCategoryDialogOpen(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  if (courseLoading || !course) {
    return <div className="p-6 text-muted-foreground animate-pulse">Loadingâ€¦</div>;
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 max-w-3xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <Button variant="ghost" size="icon" className="h-8 w-8 shrink-0" asChild>
          <Link to="/courses">
            <RiArrowLeftLine className="h-4 w-4" />
          </Link>
        </Button>
        <h1 className="text-xl font-semibold text-foreground">Edit Course</h1>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Edit "{course.name}"</CardTitle>
          <CardDescription>Update the course details below.</CardDescription>
        </CardHeader>
        <CardContent>
          <form
      onSubmit={handleSubmit(onSubmit, (validationErrors) => {
        const firstError = Object.values(validationErrors)[0];
        const message = firstError?.message;
        const errorMessage =
          typeof message === 'string'
            ? message
            : 'Please check the form fields.';
        setRootError(errorMessage);
        toast.error(errorMessage);
      })}
      noValidate
      className="space-y-5"
    >
            {rootError && (
              <Alert variant="destructive">
                <AlertDescription>{rootError}</AlertDescription>
              </Alert>
            )}

            <div className="space-y-1.5">
              <Label htmlFor="name">Name</Label>
              <Input id="name" aria-invalid={!!errors.name} {...register('name')} />
              {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
            </div>

            <div className="space-y-1.5">
              <CourseImageUpload
                value={imageUrl}
                onChange={url => {
                  setImageUrl(url);
                  setImageDirty(true);
                }}
              />
              <Label>Categories</Label>
              <CategoryMultiSelect
                categories={categories}
                value={selectedIds}
                onChange={ids => setValue('category_ids', ids, { shouldValidate: true, shouldDirty: true })}
                error={!!errors.category_ids}
                onCreateNew={() => setCategoryDialogOpen(true)}
              />
              {errors.category_ids && (
                <p className="text-sm text-destructive">{errors.category_ids.message}</p>
              )}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="description">Description</Label>
              <Textarea id="description" rows={4} {...register('description')} />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="duration">Duration (minutes)</Label>
                <Input
                  id="duration"
                  type="number"
                  min="0"
                  placeholder="e.g. 120"
                  aria-invalid={!!errors.duration}
                  {...register('duration')}
                />
                {errors.duration && (
                  <p className="text-sm text-destructive">{errors.duration.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="demo_video_url">Demo Video URL</Label>
                <Input
                  id="demo_video_url"
                  type="url"
                  placeholder="https://â€¦"
                  aria-invalid={!!errors.demo_video_url}
                  {...register('demo_video_url')}
                />
                {errors.demo_video_url && (
                  <p className="text-sm text-destructive">{errors.demo_video_url.message}</p>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="flex items-center gap-2 pt-2">
                <input
                  id="is_published"
                  type="checkbox"
                  className="h-4 w-4 rounded border-input"
                  {...register('is_published')}
                />
                <Label htmlFor="is_published" className="cursor-pointer">
                  Published
                </Label>
              </div>

              <div className="space-y-1.5">
                <Label>Status</Label>
                <Select
                  value={selectedStatus ?? 'draft'}
                  onValueChange={v =>
                    setValue('status', v as FormData['status'], { shouldValidate: true })
                  }
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="draft">Draft</SelectItem>
                    <SelectItem value="published">Published</SelectItem>
                    <SelectItem value="archived">Archived</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="space-y-4 rounded-lg border p-4">
              <div>
                <h3 className="font-medium">Additional Course Information</h3>
                <p className="text-sm text-muted-foreground">
                  Optional details displayed on the public course page.
                </p>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="level">Course Level</Label>
                  <Input id="level" placeholder="e.g. Beginner" {...register('level')} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="start_date">Start Date</Label>
                  <Input id="start_date" placeholder="e.g. 15 December 2026" {...register('start_date')} />
                </div>
              </div>

              <div className="flex items-center gap-2">
                <input
                  id="certificate"
                  type="checkbox"
                  className="h-4 w-4 rounded border-input"
                  {...register('certificate')}
                />
                <Label htmlFor="certificate" className="cursor-pointer">
                  Certificate included
                </Label>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="audience">Who This Course Is For</Label>
                <Textarea
                  id="audience"
                  rows={3}
                  placeholder={'Beginners\\nUniversity students'}
                  {...register('audience')}
                />
                <p className="text-xs text-muted-foreground">Enter one audience per line.</p>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="learning_outcomes">Learning Outcomes</Label>
                <Textarea
                  id="learning_outcomes"
                  rows={3}
                  placeholder={'Build practical skills\\nComplete real projects'}
                  {...register('learning_outcomes')}
                />
                <p className="text-xs text-muted-foreground">Enter one outcome per line.</p>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="materials_included">Materials Included</Label>
                <Textarea
                  id="materials_included"
                  rows={3}
                  placeholder={'Class notes\\nPractice files'}
                  {...register('materials_included')}
                />
                <p className="text-xs text-muted-foreground">Enter one item per line.</p>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="features">Course Features</Label>
                <Textarea
                  id="features"
                  rows={3}
                  placeholder={'Practical assignments\\nProject-based learning'}
                  {...register('features')}
                />
                <p className="text-xs text-muted-foreground">Enter one feature per line.</p>
              </div>
            </div>

            <div className="space-y-1.5">
              <Label>Curriculum</Label>
              <p className="text-sm text-muted-foreground">Organise the course into modules, classes, and topics.</p>
              <CurriculumEditor value={curriculum} onChange={setCurriculum} courseUuid={uuid} />
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <Button type="button" variant="outline" asChild>
                <Link to="/courses">Cancel</Link>
              </Button>
              <Button type="submit" disabled={isSubmitting || (!isDirty && !imageDirty)}>
                {isSubmitting ? 'Savingâ€¦' : 'Save Changes'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Dialog open={categoryDialogOpen} onOpenChange={setCategoryDialogOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Create a category</DialogTitle>
            <DialogDescription>
              Add a new category and it will be automatically selected.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmitCat(onCreateCategory)} noValidate className="space-y-4 pt-2">
            <div className="space-y-1.5">
              <Label htmlFor="cat-name">Name</Label>
              <Input
                id="cat-name"
                placeholder="e.g. Web Development"
                aria-invalid={!!catErrors.name}
                {...registerCat('name')}
              />
              {catErrors.name && (
                <p className="text-sm text-destructive">{catErrors.name.message}</p>
              )}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="cat-desc">Description (optional)</Label>
              <Textarea id="cat-desc" rows={3} {...registerCat('description')} />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setCategoryDialogOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={catSubmitting}>
                {catSubmitting ? 'Creatingâ€¦' : 'Create Category'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}





