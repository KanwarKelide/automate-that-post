"""CLI entry point: python main.py <url> [--schedule "2026-05-15 09:00"] [--no-images]"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from rich.console import Console

console = Console()


def _parse_schedule(raw: str | None) -> str | None:
    """Parse schedule string to ISO 8601. Accepts 'YYYY-MM-DD HH:MM'."""
    if not raw:
        return None
    try:
        dt = datetime.strptime(raw, "%Y-%m-%d %H:%M")
        return dt.isoformat()
    except ValueError:
        console.print(f"[red]Invalid --schedule format. Use: YYYY-MM-DD HH:MM  (e.g. 2026-05-15 09:00)[/red]")
        sys.exit(1)


def _append_log(entry: dict) -> None:
    log_path = Path("data/posts_log.json")
    data: list[dict] = []
    if log_path.exists():
        try:
            data = json.loads(log_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = []
    data.append(entry)
    log_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and schedule social media posts from a URL.")
    parser.add_argument("url", help="Source URL (YouTube video or article)")
    parser.add_argument("--schedule", metavar="DATETIME", help='Schedule time: "YYYY-MM-DD HH:MM"')
    parser.add_argument("--no-images", action="store_true", help="Skip image generation")
    args = parser.parse_args()

    schedule_at = _parse_schedule(args.schedule)

    # Lazy imports so config errors surface cleanly
    from src.extractor import extract
    from src.generator import generate
    from src.approval import run_approval
    from src.skill_memory import save_example
    from src.postiz import PostizClient

    # Step 1: Extract
    console.rule("[bold]Step 1 — Extracting content[/bold]")
    content = extract(args.url)

    if content.needs_manual_input:
        console.print(f"[yellow]Could not auto-extract content from: {args.url}[/yellow]")
        console.print("Paste the content text below (press Enter twice to finish):\n")
        lines = []
        while True:
            line = input()
            if line == "" and lines and lines[-1] == "":
                break
            lines.append(line)
        content.body = "\n".join(lines).strip()
        content.title = input("Title (optional): ").strip()

    if not content.body:
        console.print("[red]No content to process. Exiting.[/red]")
        sys.exit(1)

    console.print(f"[green]Extracted[/green] {len(content.body.split())} words from {content.source_type}")

    # Step 2: Generate
    console.rule("[bold]Step 2 — Generating posts[/bold]")
    with console.status("Calling Claude Sonnet 4.6..."):
        post = generate(content)
    console.print("[green]Done.[/green]")

    # Step 3: Images
    images: dict = {}
    if not args.no_images:
        console.rule("[bold]Step 3 — Generating images[/bold]")
        from src.image_gen import generate_all
        with console.status("Calling Gemini Imagen..."):
            images = generate_all(post.x_image_prompt, post.ig_image_prompt)
        for platform, path in images.items():
            console.print(f"[green]{platform}[/green] → {path}")
    else:
        console.print("[dim]Skipping image generation (--no-images)[/dim]")

    # Step 4: Approve
    console.rule("[bold]Step 4 — Human Approval[/bold]")
    approved = run_approval(post, images)

    if approved.x_text is None and approved.ig_caption is None:
        console.print("[yellow]Nothing approved. Exiting without scheduling.[/yellow]")
        sys.exit(0)

    # Step 5: Schedule
    if schedule_at:
        console.rule("[bold]Step 5 — Scheduling[/bold]")
        client = PostizClient()

        if approved.x_text:
            with console.status("Scheduling X post..."):
                result = client.schedule_x(approved.x_text, approved.x_image_path, schedule_at)
            console.print(f"[green]X post scheduled.[/green] ID: {result.get('id', '?')}")

        if approved.ig_caption:
            with console.status("Scheduling Instagram post..."):
                result = client.schedule_instagram(
                    approved.ig_caption,
                    approved.ig_hashtags or [],
                    approved.ig_image_path,
                    schedule_at,
                )
            console.print(f"[green]Instagram post scheduled.[/green] ID: {result.get('id', '?')}")
    else:
        console.print("\n[yellow]No --schedule provided. Posts approved but not submitted to Postiz.[/yellow]")
        console.print("Re-run with [bold]--schedule \"YYYY-MM-DD HH:MM\"[/bold] to schedule them.\n")

    # Step 6: Save to skill memory
    user_edited = (
        (approved.x_text is not None and approved.x_text != post.x_text)
        or (approved.ig_caption is not None and approved.ig_caption != post.ig_caption)
    )
    save_example(
        content=content,
        x_post=approved.x_text,
        ig_caption=approved.ig_caption,
        ig_hashtags=approved.ig_hashtags,
        user_edited=user_edited,
    )

    # Append to audit log
    _append_log({
        "timestamp": datetime.now().isoformat(),
        "url": args.url,
        "scheduled_at": schedule_at,
        "x_approved": approved.x_text is not None,
        "ig_approved": approved.ig_caption is not None,
        "user_edited": user_edited,
    })

    console.rule("[bold green]Done[/bold green]")


if __name__ == "__main__":
    main()
