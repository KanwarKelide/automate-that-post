"""Postiz API client — upload media and schedule posts."""

from __future__ import annotations

import time
from pathlib import Path

import httpx

from src.config import settings


class PostizClient:
    def __init__(self) -> None:
        self._base = settings.postiz_base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {settings.postiz_api_key}"}

    def _post(self, path: str, **kwargs) -> dict:
        url = f"{self._base}{path}"
        for attempt in range(3):
            try:
                r = httpx.post(url, headers=self._headers, timeout=30, **kwargs)
                r.raise_for_status()
                return r.json()
            except httpx.HTTPStatusError as exc:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        return {}  # unreachable

    def upload_media(self, image_path: Path) -> str:
        """Upload an image file and return its media ID."""
        with open(image_path, "rb") as f:
            result = self._post("/media/upload", files={"file": (image_path.name, f, "image/png")})
        return result["id"]

    def schedule_post(
        self,
        integration_id: str,
        text: str,
        media_id: str | None,
        schedule_at: str,
    ) -> dict:
        """Create a scheduled post. schedule_at is ISO 8601 string."""
        payload: dict = {
            "integrationId": integration_id,
            "value": [{"content": text}],
            "date": schedule_at,
        }
        if media_id:
            payload["value"][0]["media"] = [{"id": media_id}]
        return self._post("/posts", json=payload)

    def schedule_x(self, text: str, image_path: Path | None, schedule_at: str) -> dict:
        media_id = self.upload_media(image_path) if image_path else None
        return self.schedule_post(settings.postiz_x_integration_id, text, media_id, schedule_at)

    def schedule_instagram(
        self, caption: str, hashtags: list[str], image_path: Path | None, schedule_at: str
    ) -> dict:
        full_caption = caption + "\n\n" + " ".join(f"#{t}" for t in hashtags)
        media_id = self.upload_media(image_path) if image_path else None
        return self.schedule_post(settings.postiz_ig_integration_id, full_caption, media_id, schedule_at)
