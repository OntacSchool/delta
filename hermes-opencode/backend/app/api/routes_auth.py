from __future__ import annotations

from fastapi import APIRouter

from ..core.config import get_settings
from ..opencode.factory import get_opencode_client

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/status")
async def auth_status() -> dict:
    settings = get_settings()
    client = get_opencode_client()
    status = await client.auth_status()
    return {
        "mode": status.mode,
        "configured_mode": settings.opencode_mode,
        "available": status.available,
        "authenticated": status.authenticated,
        "version": status.version,
        "providers": status.providers,
        "model": settings.opencode_model,
        "detail": status.detail,
    }
