"""Generate platform-specific post content via Claude Sonnet 4.6."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import anthropic

from src.extractor import ContentPayload
from src.skill_memory import load_examples

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

_TOOL_SCHEMA = {
    "name": "generate_posts",
    "description": "Output structured social media posts for X and Instagram.",
    "input_schema": {
        "type": "object",
        "properties": {
            "x": {
                "type": "object",
                "properties": {
                    "post_text": {"type": "string", "description": "Tweet text, max 280 chars"},
                    "image_prompt": {"type": "string", "description": "Detailed prompt for image generation (1200x675)"},
                },
                "required": ["post_text", "image_prompt"],
            },
            "instagram": {
                "type": "object",
                "properties": {
                    "caption": {"type": "string", "description": "Instagram caption with hook and CTA"},
                    "hashtags": {"type": "array", "items": {"type": "string"}, "description": "5-10 hashtags without #"},
                    "image_prompt": {"type": "string", "description": "Detailed prompt for image generation (1080x1080)"},
                },
                "required": ["caption", "hashtags", "image_prompt"],
            },
        },
        "required": ["x", "instagram"],
    },
}


@dataclass
class GeneratedPost:
    x_text: str
    x_image_prompt: str
    ig_caption: str
    ig_hashtags: list[str]
    ig_image_prompt: str


def _build_system_prompt() -> str:
    system = (PROMPTS_DIR / "system.md").read_text(encoding="utf-8")
    x_rules = (PROMPTS_DIR / "x_platform.md").read_text(encoding="utf-8")
    ig_rules = (PROMPTS_DIR / "instagram_platform.md").read_text(encoding="utf-8")
    return f"{system}\n\n{x_rules}\n\n{ig_rules}"


def _build_user_message(content: ContentPayload, examples: list[dict]) -> str:
    parts = []

    if examples:
        parts.append("<past_examples>")
        for i, ex in enumerate(examples, 1):
            parts.append(f"""<example_{i}>
<source_summary>{ex['input_summary']}</source_summary>
<x_post>{ex['x_post']}</x_post>
<ig_caption>{ex['ig_caption']}</ig_caption>
</example_{i}>""")
        parts.append("</past_examples>\n")

    parts.append(f"<source_url>{content.url}</source_url>")
    if content.title:
        parts.append(f"<title>{content.title}</title>")
    parts.append(f"<content>\n{content.body}\n</content>")
    parts.append("\nGenerate posts for X and Instagram based on the source content above.")

    return "\n".join(parts)


def generate(content: ContentPayload) -> GeneratedPost:
    client = anthropic.Anthropic()
    examples = load_examples(n=5)

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        temperature=0.7,  # type: ignore[arg-type]
        system=_build_system_prompt(),
        tools=[_TOOL_SCHEMA],  # type: ignore[list-item]
        tool_choice={"type": "tool", "name": "generate_posts"},
        messages=[{"role": "user", "content": _build_user_message(content, examples)}],
    )

    for block in message.content:
        if block.type == "tool_use" and block.name == "generate_posts":
            data = block.input
            return GeneratedPost(
                x_text=data["x"]["post_text"],
                x_image_prompt=data["x"]["image_prompt"],
                ig_caption=data["instagram"]["caption"],
                ig_hashtags=data["instagram"]["hashtags"],
                ig_image_prompt=data["instagram"]["image_prompt"],
            )

    raise RuntimeError("Claude did not return a generate_posts tool call.")
