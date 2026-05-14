"""Extract content from URLs — YouTube, articles, or generic pages."""

from __future__ import annotations

import re
from dataclasses import dataclass

import trafilatura
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound


@dataclass
class ContentPayload:
    url: str
    title: str
    body: str
    source_type: str  # "youtube" | "article" | "unknown"
    needs_manual_input: bool = False


def _extract_youtube_id(url: str) -> str | None:
    patterns = [
        r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})",
    ]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None


def _is_youtube(url: str) -> bool:
    return "youtube.com" in url or "youtu.be" in url


def extract(url: str) -> ContentPayload:
    if _is_youtube(url):
        return _extract_youtube(url)
    return _extract_article(url)


def _extract_youtube(url: str) -> ContentPayload:
    video_id = _extract_youtube_id(url)
    if not video_id:
        return ContentPayload(url=url, title="YouTube Video", body="", source_type="youtube", needs_manual_input=True)

    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        transcript = " ".join(seg["text"] for seg in transcript_list)
    except (TranscriptsDisabled, NoTranscriptFound):
        # Fall back to trying other languages
        try:
            transcript_obj = YouTubeTranscriptApi.list_transcripts(video_id)
            transcript_list = next(iter(transcript_obj)).fetch()
            transcript = " ".join(seg.text for seg in transcript_list)
        except Exception:
            return ContentPayload(
                url=url,
                title="YouTube Video",
                body="",
                source_type="youtube",
                needs_manual_input=True,
            )

    # Truncate to ~4000 words to stay within token budget
    words = transcript.split()
    if len(words) > 4000:
        transcript = " ".join(words[:4000]) + " [transcript truncated]"

    return ContentPayload(url=url, title=f"YouTube video ({video_id})", body=transcript, source_type="youtube")


def _extract_article(url: str) -> ContentPayload:
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        return ContentPayload(url=url, title="", body="", source_type="unknown", needs_manual_input=True)

    text = trafilatura.extract(downloaded, include_comments=False, include_tables=False)
    metadata = trafilatura.extract_metadata(downloaded)

    title = (metadata.title if metadata and metadata.title else "") or ""
    body = text or ""

    if not body.strip():
        return ContentPayload(url=url, title=title, body="", source_type="unknown", needs_manual_input=True)

    # Truncate to ~4000 words
    words = body.split()
    if len(words) > 4000:
        body = " ".join(words[:4000]) + " [article truncated]"

    return ContentPayload(url=url, title=title, body=body, source_type="article")
