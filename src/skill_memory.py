"""Persist approved posts as few-shot examples for future Claude calls."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from src.extractor import ContentPayload

MEMORY_FILE = Path(__file__).parent.parent / "data" / "skill_memory.json"


def load_examples(n: int = 5) -> list[dict]:
    """Return the last n approved examples for use as few-shot context."""
    if not MEMORY_FILE.exists():
        return []
    data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    return data[-n:] if data else []


def save_example(
    content: ContentPayload,
    x_post: str | None,
    ig_caption: str | None,
    ig_hashtags: list[str] | None,
    user_edited: bool = False,
    notes: str = "",
) -> None:
    data: list[dict] = []
    if MEMORY_FILE.exists():
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))

    # Summarise input to ~2 sentences for the few-shot context
    words = content.body.split()
    summary = " ".join(words[:60]) + ("..." if len(words) > 60 else "")

    entry = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat(),
        "input_url": content.url,
        "input_summary": summary,
        "source_type": content.source_type,
        "x_post": x_post or "",
        "ig_caption": ig_caption or "",
        "ig_hashtags": ig_hashtags or [],
        "user_edits": user_edited,
        "notes": notes,
    }
    data.append(entry)
    MEMORY_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
