from __future__ import annotations

import re
import uuid
import zipfile
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, UploadFile

PRIVATE_ROOT = Path("/app/private_uploads").resolve()
MAX_RESUME_SIZE = 5 * 1024 * 1024

ALLOWED = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def save_resume_content(extension: str, data: bytes) -> None:
    if extension == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise HTTPException(415, "Invalid PDF resume.")
        return

    if extension == ".doc":
        if not data.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
            raise HTTPException(415, "Invalid DOC resume.")
        return

    if extension == ".docx":
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                names = set(archive.namelist())
                if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                    raise ValueError("Invalid DOCX")
        except Exception:
            raise HTTPException(415, "Invalid DOCX resume.")
        return


async def save_resume(upload: UploadFile) -> dict:
    original = Path((upload.filename or "").replace("\\", "/")).name
    extension = Path(original).suffix.lower()

    if extension not in ALLOWED:
        raise HTTPException(415, "Only PDF, DOC and DOCX resumes are accepted.")

    data = await upload.read(MAX_RESUME_SIZE + 1)
    if not data:
        raise HTTPException(422, "Resume file is empty.")
    if len(data) > MAX_RESUME_SIZE:
        raise HTTPException(413, "Resume must not exceed 5 MB.")

    save_resume_content(extension, data)

    folder = PRIVATE_ROOT / "career"
    folder.mkdir(parents=True, exist_ok=True)

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", original)[:120]
    storage_key = f"career/{uuid.uuid4().hex}_{safe_name}"
    destination = (PRIVATE_ROOT / storage_key).resolve()

    if not destination.is_relative_to(PRIVATE_ROOT):
        raise HTTPException(400, "Invalid resume filename.")

    destination.write_bytes(data)

    return {
        "storage_key": storage_key,
        "filename": original[:255],
        "content_type": ALLOWED[extension],
        "size_bytes": len(data),
        "path": destination,
    }


def career_resume_path(storage_key: str) -> Path:
    path = (PRIVATE_ROOT / storage_key).resolve()
    if not path.is_relative_to(PRIVATE_ROOT) or not path.is_file():
        raise HTTPException(404, "Resume not found.")
    return path