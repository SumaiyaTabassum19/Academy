import { useState } from 'react';
import { toast } from 'sonner';

import { getApiErrorMessage } from '@/lib/api';
import { useUploadCourseImageMutation } from '@/lib/queries';
import { Button } from '@/components/ui/button';

type Props = {
  value: string;
  onChange: (url: string) => void;
};

export function CourseImageUpload({ value, onChange }: Props) {
  const upload = useUploadCourseImageMutation();
  const [inputKey, setInputKey] = useState(0);

  async function handleFile(file?: File) {
    if (!file) return;

    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      toast.error('Choose a JPG, PNG or WebP image.');
      setInputKey(key => key + 1);
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      toast.error('Image size must not exceed 5 MB.');
      setInputKey(key => key + 1);
      return;
    }

    try {
      const url = await upload.mutateAsync(file);
      onChange(url);
      toast.success('Course image uploaded.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setInputKey(key => key + 1);
    }
  }

  return (
    <div className="space-y-3 rounded-lg border p-4">
      <div>
        <h3 className="font-semibold">Course Image</h3>
        <p className="text-sm text-muted-foreground">
          JPG, PNG or WebP. Maximum 5 MB.
        </p>
      </div>

      {value && (
        <div className="overflow-hidden rounded-lg border">
          <img
            src={value}
            alt="Course preview"
            className="max-h-64 w-full object-cover"
          />
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <input
          key={inputKey}
          type="file"
          accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
          disabled={upload.isPending}
          onChange={event => void handleFile(event.target.files?.[0])}
          className="block w-full max-w-sm text-sm file:mr-3 file:rounded-md file:border-0 file:bg-secondary file:px-3 file:py-2 file:font-medium"
        />

        {upload.isPending && (
          <span className="text-sm text-muted-foreground">Uploading image…</span>
        )}

        {value && (
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={upload.isPending}
            onClick={() => onChange('')}
          >
            Remove image
          </Button>
        )}
      </div>
    </div>
  );
}