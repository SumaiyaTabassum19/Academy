import { createFileRoute, Link, useNavigate } from '@tanstack/react-router';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import { RiArrowLeftLine } from '@remixicon/react';

import {
  courseCategoriesQueryOptions,
  useCreateCategoryMutation,
  useCreateCourseMutation,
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
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';

export const Route = createFileRoute('/_authenticated/courses/new')({
  loader: ({ context }) => context.queryClient.ensureQueryData(courseCategoriesQueryOptions()),
  component: NewCoursePage,
});

const courseSchema = z.object({
  name: z.string().min(1, 'Name is required').max(300),
  category_ids: z.array(z.number().int().positive()).min(1, 'Select at least one category'),
  description: z.string().max(5000).optional(),
  demo_video_url: z.string().url('Enter a valid URL').max(500).optional().or(z.literal('')),
  duration: z.coerce.number().int().nonnegative().optional(),
  is_published: z.boolean().default(false),
  level: z.string().max(100).optional(),
  start_date: z.string().optional(),
  certificate: z.boolean().default(false),
  audience: z.string().optional(),
  learning_outcomes: z.string().optional(),
  materials_included: z.string().optional(),
  features: z.string().optional(),
});

type CourseFormInput = z.input<typeof courseSchema>;
type CourseFormData = z.output<typeof courseSchema>;

function parseLines(value?: string): string[] {
  return (value ?? "").split(/\\r?\\n/).map(item => item.trim()).filter(Boolean);
}

function cleanOptional(value?: string): string | null {
  return value?.trim() || null;
}

const categorySchema = z.object({
  name: z.string().min(1, 'Name is required').max(200),
  description: z.string().max(1000).optional(),
});

type CategoryFormData = z.infer<typeof categorySchema>;

function NewCoursePage() {
  const navigate = useNavigate();
  const [categoryDialogOpen, setCategoryDialogOpen] = useState(false);
  const [rootError, setRootError] = useState('');
  const [curriculum, setCurriculum] = useState<CurriculumModule[]>([]);
  const [imageUrl, setImageUrl] = useState('');

  const { data: categoriesData } = useQuery(courseCategoriesQueryOptions());
  const categories = categoriesData?.items ?? [];

  const createCourse = useCreateCourseMutation();
  const createCategory = useCreateCategoryMutation();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<CourseFormInput, unknown, CourseFormData>({
    resolver: zodResolver(courseSchema),
    defaultValues: {
      category_ids: [],
      certificate: false,
      level: "",
      start_date: "",
      audience: "",
      learning_outcomes: "",
      materials_included: "",
      features: "",
    },
  });

  const {
    register: registerCat,
    handleSubmit: handleSubmitCat,
    reset: resetCat,
    formState: { errors: catErrors, isSubmitting: catSubmitting },
  } = useForm<CategoryFormData>({ resolver: zodResolver(categorySchema) });

  const selectedIds = watch('category_ids') ?? [];

  async function onSubmit(values: CourseFormData) {
    setRootError('');
    try {
      const course = await createCourse.mutateAsync({
        name: values.name,
        category_ids: values.category_ids,
        description: values.description || undefined,
        demo_video_url: values.demo_video_url || undefined,
        duration: values.duration || undefined,
        is_published: values.is_published,
        meta: {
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
        curriculum: curriculum.length > 0 ? curriculum : undefined,
      });
      toast.success(`"${course.name}" created successfully!`);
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
        setValue('category_ids', [...selectedIds, category.id], { shouldValidate: true });
      }
      resetCat();
      setCategoryDialogOpen(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    }
  }

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 max-w-3xl mx-auto">
      {/* Page header */}
      <div className="flex items-center gap-3 mb-6">
        <Button variant="ghost" size="icon" className="h-8 w-8 shrink-0" asChild>
          <Link to="/courses">
            <RiArrowLeftLine className="h-4 w-4" />
          </Link>
        </Button>
        <h1 className="text-xl font-semibold text-foreground">New Course</h1>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Create a course</CardTitle>
          <CardDescription>Fill in the details below to create a new course.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-5">
            {rootError && (
              <Alert variant="destructive">
                <AlertDescription>{rootError}</AlertDescription>
              </Alert>
            )}

            <div className="space-y-1.5">
              <Label htmlFor="name">Name</Label>
              <Input
                id="name"
                placeholder="e.g. Python for Beginners"
                aria-invalid={!!errors.name}
                {...register('name')}
              />
              {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
            </div>

            <div className="space-y-1.5">
              <CourseImageUpload value={imageUrl} onChange={setImageUrl} />
              <Label>Categories</Label>
              <CategoryMultiSelect
                categories={categories}
                value={selectedIds}
                onChange={ids => setValue('category_ids', ids, { shouldValidate: true })}
                error={!!errors.category_ids}
                onCreateNew={() => setCategoryDialogOpen(true)}
              />
              {errors.category_ids && (
                <p className="text-sm text-destructive">{errors.category_ids.message}</p>
              )}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="description">Description</Label>
              <Textarea
                id="description"
                placeholder="What will students learn?"
                rows={4}
                {...register('description')}
              />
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
                  placeholder="https://…"
                  aria-invalid={!!errors.demo_video_url}
                  {...register('demo_video_url')}
                />
                {errors.demo_video_url && (
                  <p className="text-sm text-destructive">{errors.demo_video_url.message}</p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <input
                id="is_published"
                type="checkbox"
                className="h-4 w-4 rounded border-input"
                {...register('is_published')}
              />
              <Label htmlFor="is_published" className="cursor-pointer">
                Publish immediately
              </Label>
            </div>

            <div className="space-y-4 rounded-lg border p-4">
              <div>
                <h3 className="font-semibold">Additional Course Information</h3>
                <p className="text-sm text-muted-foreground">
                  Optional information displayed on the public course page. Enter one item per line in list fields.
                </p>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="level">Course Level</Label>
                  <Input id="level" placeholder="Beginner / Intermediate / Advanced" {...register('level')} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="start_date">Start Date</Label>
                  <Input id="start_date" type="date" {...register('start_date')} />
                </div>
              </div>

              <div className="flex items-center gap-2">
                <input id="certificate" type="checkbox" className="h-4 w-4 rounded border-input" {...register('certificate')} />
                <Label htmlFor="certificate" className="cursor-pointer">Certificate is provided</Label>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="audience">Target Audience (one per line)</Label>
                <Textarea id="audience" rows={3} placeholder={"Beginners\\nUniversity students"} {...register('audience')} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="learning_outcomes">Learning Outcomes (one per line)</Label>
                <Textarea id="learning_outcomes" rows={4} placeholder={"Build responsive websites\\nWork with APIs"} {...register('learning_outcomes')} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="materials_included">Materials Included (one per line)</Label>
                <Textarea id="materials_included" rows={3} placeholder={"Source code\\nDownloadable resources"} {...register('materials_included')} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="features">Course Features (one per line)</Label>
                <Textarea id="features" rows={3} placeholder={"Practical projects\\nLifetime access"} {...register('features')} />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label>Curriculum</Label>
              <p className="text-sm text-muted-foreground">Organise the course into modules, classes, and topics.</p>
              <CurriculumEditor value={curriculum} onChange={setCurriculum} />
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <Button type="button" variant="outline" asChild>
                <Link to="/courses">Cancel</Link>
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting ? 'Creating…' : 'Create Course'}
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
              Add a new category and it will be automatically selected for your course.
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
              <Label htmlFor="cat-description">Description (optional)</Label>
              <Textarea
                id="cat-description"
                placeholder="Brief description of this category…"
                rows={3}
                {...registerCat('description')}
              />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setCategoryDialogOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={catSubmitting}>
                {catSubmitting ? 'Creating…' : 'Create Category'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}


