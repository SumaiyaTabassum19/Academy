from __future__ import annotations

import re
import uuid
import zipfile
from io import BytesIO
from pathlib import Path
from fastapi import HTTPException, UploadFile

PRIVATE_ROOT = Path("/app/private_uploads").resolve()
MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_FILES = 5

ALLOWED = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

def _validate_content(extension: str, data: bytes) -> None:
    if extension == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise HTTPException(415, "The uploaded PDF file is invalid.")
        return

    if extension == ".doc":
        if not data.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
            raise HTTPException(415, "The uploaded DOC file is invalid.")
        return

    if extension == ".docx":
        if not data.startswith(b"PK\x03\x04"):
            raise HTTPException(415, "The uploaded DOCX file is invalid.")
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                names = set(archive.namelist())
                if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                    raise ValueError("Invalid DOCX structure")
        except Exception:
            raise HTTPException(415, "The uploaded DOCX file is invalid.")
        return

async def save_attachments(files: list[UploadFile] | None, module: str) -> list[dict]:
    files = [item for item in (files or []) if item and item.filename]
    if len(files) > MAX_FILES:
        raise HTTPException(422, "You can upload a maximum of 5 files.")

    saved: list[Path] = []
    result: list[dict] = []

    try:
        folder = PRIVATE_ROOT / "service_requests" / module
        folder.mkdir(parents=True, exist_ok=True)

        for upload in files:
            original = Path(upload.filename.replace("\\", "/")).name
            extension = Path(original).suffix.lower()

            if extension not in ALLOWED:
                raise HTTPException(415, "Only PDF, DOC and DOCX files are allowed.")

            data = await upload.read(MAX_FILE_SIZE + 1)
            if not data:
                raise HTTPException(422, f"{original} is empty.")
            if len(data) > MAX_FILE_SIZE:
                raise HTTPException(413, f"{original} exceeds the 10 MB limit.")

            _validate_content(extension, data)

            safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", original)[:120]
            file_id = uuid.uuid4()
            storage_key = f"service_requests/{module}/{file_id.hex}_{safe_name}"
            destination = (PRIVATE_ROOT / storage_key).resolve()

            if not destination.is_relative_to(PRIVATE_ROOT):
                raise HTTPException(400, "Invalid upload filename.")

            destination.write_bytes(data)
            saved.append(destination)

            result.append({
                "uuid": str(file_id),
                "storage_key": storage_key,
                "original_filename": original[:255],
                "mime_type": ALLOWED[extension],
                "size_bytes": len(data),
            })

        return result
    except Exception:
        for path in saved:
            path.unlink(missing_ok=True)
        raise

def attachment_path(storage_key: str) -> Path:
    path = (PRIVATE_ROOT / storage_key).resolve()
    if not path.is_relative_to(PRIVATE_ROOT) or not path.is_file():
        raise HTTPException(404, "Attachment not found.")
    return path
