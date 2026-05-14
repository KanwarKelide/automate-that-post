"""Rich CLI approval workflow — approve, edit, or skip each platform's draft."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.text import Text

from src.generator import GeneratedPost

console = Console()


@dataclass
class ApprovedPost:
    x_text: str | None
    x_image_path: Path | None
    ig_caption: str | None
    ig_hashtags: list[str] | None
    ig_image_path: Path | None


def _prompt_choice(label: str) -> str:
    return Prompt.ask(
        f"\n[bold]{label}[/bold]",
        choices=["a", "e", "s"],
        default="a",
        show_choices=True,
        show_default=True,
    )


def _edit_text(current: str, label: str) -> str:
    console.print(f"\n[dim]Current {label} (paste your edit below, press Enter twice to finish):[/dim]")
    console.print(Panel(current, border_style="dim"))
    lines = []
    console.print("[dim]> [/dim]", end="")
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "" and lines and lines[-1] == "":
            break
        lines.append(line)
    edited = "\n".join(lines).strip()
    return edited if edited else current


def run_approval(post: GeneratedPost, images: dict[str, Path]) -> ApprovedPost:
    console.rule("[bold blue]Review Your Drafts[/bold blue]")

    # --- X ---
    console.print("\n")
    char_count = len(post.x_text)
    count_color = "green" if char_count <= 280 else "red"
    x_panel_content = Text()
    x_panel_content.append(post.x_text)
    x_panel_content.append(f"\n\n[{char_count} chars]", style=count_color)
    if "x" in images:
        x_panel_content.append(f"\nImage: {images['x']}", style="dim")

    console.print(Panel(x_panel_content, title="[bold cyan]X (Twitter)[/bold cyan]", border_style="cyan"))

    x_choice = _prompt_choice("[A]pprove / [E]dit / [S]kip X post")
    x_text = None
    x_image = None
    if x_choice == "a":
        x_text = post.x_text
        x_image = images.get("x")
    elif x_choice == "e":
        x_text = _edit_text(post.x_text, "X post")
        x_image = images.get("x")
        console.print(f"[green]Saved.[/green] ({len(x_text)} chars)")

    # --- Instagram ---
    console.print("\n")
    hashtag_str = " ".join(f"#{t}" for t in post.ig_hashtags)
    ig_full = f"{post.ig_caption}\n\n{hashtag_str}"
    ig_panel_content = Text()
    ig_panel_content.append(ig_full)
    if "instagram" in images:
        ig_panel_content.append(f"\nImage: {images['instagram']}", style="dim")

    console.print(Panel(ig_panel_content, title="[bold magenta]Instagram[/bold magenta]", border_style="magenta"))

    ig_choice = _prompt_choice("[A]pprove / [E]dit / [S]kip Instagram post")
    ig_caption = None
    ig_hashtags = None
    ig_image = None
    if ig_choice == "a":
        ig_caption = post.ig_caption
        ig_hashtags = post.ig_hashtags
        ig_image = images.get("instagram")
    elif ig_choice == "e":
        ig_caption = _edit_text(post.ig_caption, "Instagram caption")
        ig_hashtags = post.ig_hashtags
        ig_image = images.get("instagram")
        console.print("[green]Saved.[/green]")

    if x_text is None and ig_caption is None:
        console.print("\n[yellow]All posts skipped. Nothing to schedule.[/yellow]")

    return ApprovedPost(
        x_text=x_text,
        x_image_path=x_image,
        ig_caption=ig_caption,
        ig_hashtags=ig_hashtags,
        ig_image_path=ig_image,
    )
