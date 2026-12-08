import asyncio
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.modules.course.infrastructure.persistence.video_models import (
    CourseVideoAssetModel,
)

logger = logging.getLogger(__name__)

PRIVATE_VIDEO_ROOT = Path("/app/private_uploads/course-videos")


async def _run(*args: str) -> tuple[int, str, str]:
    process = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    return (
        process.returncode or 0,
        stdout.decode(errors="replace"),
        stderr.decode(errors="replace"),
    )


async def process_course_video_asset(asset_id: int) -> None:
    """Transcode an uploaded source file into private HLS output."""

    async with AsyncSessionLocal() as session:
        asset = await session.get(CourseVideoAssetModel, asset_id)
        if asset is None:
            return

        asset.status = "processing"
        asset.error_message = None
        await session.commit()

        source_path = PRIVATE_VIDEO_ROOT / asset.source_key
        output_dir = source_path.parent / "hls"
        playlist_path = output_dir / "index.m3u8"

    try:
        output_dir.mkdir(parents=True, exist_ok=True)

        probe_code, probe_out, probe_err = await _run(
            "ffprobe",
            "-v", "error",
            "-show_entries",
            "format=duration:stream=codec_type,width,height",
            "-of", "json",
            str(source_path),
        )

        if probe_code != 0:
            raise RuntimeError(f"Invalid or unsupported video: {probe_err[-1500:]}")

        metadata = json.loads(probe_out)
        streams = metadata.get("streams", [])
        video_stream = next(
            (stream for stream in streams if stream.get("codec_type") == "video"),
            None,
        )

        if video_stream is None:
            raise RuntimeError("Uploaded file does not contain a video stream.")

        duration = metadata.get("format", {}).get("duration")

        ffmpeg_code, _, ffmpeg_err = await _run(
            "ffmpeg",
            "-y",
            "-i", str(source_path),
            "-map", "0:v:0",
            "-map", "0:a:0?",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "128k",
            "-f", "hls",
            "-hls_time", "6",
            "-hls_playlist_type", "vod",
            "-hls_segment_filename", str(output_dir / "segment_%05d.ts"),
            str(playlist_path),
        )

        if ffmpeg_code != 0 or not playlist_path.is_file():
            raise RuntimeError(f"FFmpeg processing failed: {ffmpeg_err[-2000:]}")

        if not list(output_dir.glob("segment_*.ts")):
            raise RuntimeError("FFmpeg did not produce any HLS segments.")

        async with AsyncSessionLocal() as session:
            asset = await session.get(CourseVideoAssetModel, asset_id)
            if asset is None:
                return

            # Deactivate the previous ready asset before activating this one.
            previous_assets = (
                await session.execute(
                    select(CourseVideoAssetModel).where(
                        CourseVideoAssetModel.course_id == asset.course_id,
                        CourseVideoAssetModel.lesson_key == asset.lesson_key,
                        CourseVideoAssetModel.is_active.is_(True),
                        CourseVideoAssetModel.id != asset.id,
                    )
                )
            ).scalars().all()

            for previous in previous_assets:
                previous.is_active = False

            asset.hls_key = str(playlist_path.relative_to(PRIVATE_VIDEO_ROOT))
            asset.duration_seconds = float(duration) if duration else None
            asset.width = video_stream.get("width")
            asset.height = video_stream.get("height")
            asset.status = "ready"
            asset.is_active = True
            asset.error_message = None
            asset.processed_at = datetime.now(UTC)

            await session.commit()

    except Exception as exc:
        logger.exception("Course video processing failed: asset_id=%s", asset_id)

        async with AsyncSessionLocal() as session:
            asset = await session.get(CourseVideoAssetModel, asset_id)
            if asset is not None:
                asset.status = "failed"
                asset.is_active = False
                asset.error_message = str(exc)[:4000]
                asset.processed_at = datetime.now(UTC)
                await session.commit()
