import { useEffect, useState } from 'react';
import { toast } from 'sonner';

import { api, getApiErrorMessage } from '@/lib/api';
import { Button } from '@/components/ui/button';

type VideoStatus = {
  status: string;
  is_active?: boolean;
  original_filename?: string;
  file_size_bytes?: number;
  duration_seconds?: number | null;
  width?: number | null;
  height?: number | null;
  error_message?: string | null;
  processed_at?: string | null;
};

type Props = {
  courseUuid: string;
  lessonKey: string;
};

const MAX_VIDEO_BYTES = 2 * 1024 * 1024 * 1024;

function formatBytes(bytes?: number) {
  if (!bytes) return '';
  return `${(bytes / (1024 ** 3)).toFixed(2)} GB`;
}

export function LessonVideoUpload({ courseUuid, lessonKey }: Props) {
  const [video, setVideo] = useState<VideoStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [checking, setChecking] = useState(true);
  const [inputKey, setInputKey] = useState(0);

  const endpoint =
    `/courses/${encodeURIComponent(courseUuid)}/lessons/${encodeURIComponent(lessonKey)}/video`;

  async function loadStatus() {
    try {
      const response = await api.get(endpoint);
      const payload = response.data?.data ?? response.data;
      setVideo(payload as VideoStatus);
    } catch {
      // A lesson without an uploaded video is a normal state.
      setVideo(null);
    } finally {
      setChecking(false);
    }
  }

  useEffect(() => {
    void loadStatus();
  }, [courseUuid, lessonKey]);

  useEffect(() => {
    if (!video || !['uploaded', 'processing'].includes(video.status)) return;

    const timer = window.setInterval(() => {
      void loadStatus();
    }, 3000);

    return () => window.clearInterval(timer);
  }, [video?.status, courseUuid, lessonKey]);

  async function handleUpload(file?: File) {
    if (!file) return;

    if (file.size <= 0 || file.size > MAX_VIDEO_BYTES) {
      toast.error('Video must be larger than 0 bytes and no larger than 2 GB.');
      setInputKey(key => key + 1);
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    setLoading(true);

    try {
      const response = await api.post(endpoint, formData);
      const payload = response.data?.data ?? response.data;

      setVideo({
        status: payload.status ?? 'uploaded',
        original_filename: file.name,
        file_size_bytes: file.size,
      });

      toast.success('Video uploaded. Processing has started.');
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setLoading(false);
      setInputKey(key => key + 1);
    }
  }

  const status = video?.status;
  const ready = status === 'ready' && video?.is_active !== false;

  return (
    <div className="mt-3 space-y-2 rounded-md border border-dashed border-border bg-background p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-sm font-medium">Lesson Video</p>
          <p className="text-xs text-muted-foreground">
            Upload a source video. It will be converted to protected HLS playback.
          </p>
        </div>

        {ready ? (
          <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-medium text-emerald-700">
            Ready
          </span>
        ) : status === 'failed' ? (
          <span className="rounded-full bg-destructive/10 px-2.5 py-1 text-xs font-medium text-destructive">
            Processing failed
          </span>
        ) : status === 'uploaded' || status === 'processing' ? (
          <span className="rounded-full bg-amber-100 px-2.5 py-1 text-xs font-medium text-amber-800">
            {status === 'uploaded' ? 'Uploaded' : 'Processing'}
          </span>
        ) : null}
      </div>

      {video?.original_filename && (
        <div className="text-xs text-muted-foreground">
          <p className="break-all">{video.original_filename}</p>
          {video.file_size_bytes ? <p>{formatBytes(video.file_size_bytes)}</p> : null}
          {video.duration_seconds ? (
            <p>Duration: {Math.round(video.duration_seconds / 60)} min</p>
          ) : null}
          {video.width && video.height ? (
            <p>Resolution: {video.width} × {video.height}</p>
          ) : null}
        </div>
      )}

      {status === 'failed' && video?.error_message && (
        <p className="text-xs text-destructive break-words">
          {video.error_message}
        </p>
      )}

      {checking && !video && (
        <p className="text-xs text-muted-foreground">Checking video status…</p>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <input
          key={inputKey}
          type="file"
          accept="video/*,.mkv,.avi,.wmv,.flv,.mov,.mpeg,.mpg,.3gp,.m4v"
          disabled={loading || status === 'uploaded' || status === 'processing'}
          onChange={event => void handleUpload(event.target.files?.[0])}
          className="block w-full max-w-sm text-xs file:mr-3 file:rounded-md file:border-0 file:bg-secondary file:px-3 file:py-2 file:font-medium"
        />

        {loading && (
          <span className="text-xs text-muted-foreground">Uploading video…</span>
        )}

        <Button
          type="button"
          variant="ghost"
          size="sm"
          disabled={loading || status === 'uploaded' || status === 'processing'}
          onClick={() => void loadStatus()}
        >
          Refresh status
        </Button>
      </div>

      <p className="text-xs text-muted-foreground">
        Maximum 2 GB. FFmpeg-supported video formats are accepted. Uploading a new
        video replaces the active video only after successful processing.
      </p>
    </div>
  );
}

