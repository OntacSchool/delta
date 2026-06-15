"""Document preview API — accepts HWP / HWPX uploads and returns HTML."""
from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

from ..document.hwp_parser import parse_hwp
from ..document.hwpx_parser import parse_hwpx
from ..document.renderer import render_html

router = APIRouter(prefix="/api/document", tags=["document"])

_MAX_BYTES = 50 * 1024 * 1024  # 50 MB


@router.post("/preview", response_class=HTMLResponse, summary="Upload HWP/HWPX → HTML")
async def preview(file: UploadFile = File(...)) -> str:
    data = await file.read()
    if len(data) > _MAX_BYTES:
        raise HTTPException(413, "File too large (max 50 MB)")

    name = file.filename or ""
    ext  = name.rsplit(".", 1)[-1].lower() if "." in name else ""

    try:
        if ext == "hwpx" or (ext not in ("hwp",) and data[:2] == b"PK"):
            doc = parse_hwpx(data)
        else:
            doc = parse_hwp(data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(500, f"Parsing failed: {exc}") from exc

    return render_html(doc)


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}
