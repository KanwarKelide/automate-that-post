# /create-post

Generate platform-specific social media posts from a URL, review them, and schedule them via Postiz.

## Usage

```
/create-post <url> [--schedule "YYYY-MM-DD HH:MM"] [--no-images]
```

**Examples:**
```
/create-post https://youtu.be/abc123
/create-post https://techcrunch.com/article --schedule "2026-05-15 09:00"
/create-post https://youtu.be/abc123 --no-images
```

## What this does

1. **Extract** — pulls transcript (YouTube) or article text from the URL
2. **Generate** — Claude Sonnet 4.6 writes an X tweet + Instagram caption, plus image prompts
3. **Image** — Gemini Imagen generates a 16:9 image for X and a 1:1 image for Instagram
4. **Approve** — you review each draft in the terminal and approve / edit / skip
5. **Schedule** — approved posts are sent to Postiz with your schedule time
6. **Learn** — approved posts are saved to `data/skill_memory.json` and improve future runs

## How the skill improves

Every approved post is stored as a few-shot example. On the next run, Claude sees your last 5 approved posts as context — so tone, style, and formatting naturally converge toward what you've validated. If you edit a draft before approving, that edited version is what gets saved.

## Running it

```bash
cd E:\Claude-code\SM-Post-Automation
uv run python main.py <url> [--schedule "YYYY-MM-DD HH:MM"]
```

Or ask me (Claude) to run it for you:
> "Run the pipeline on https://youtu.be/xyz and schedule for tomorrow 9am"

## Requirements

All keys must be set in `.env` — see `.env.example` and `docs/SETUP.md`.

## Phase 2 roadmap

- LinkedIn and YouTube Community posts
- Web-based approval UI
- Self-hosted Postiz via Docker (migration guide in `docs/SETUP.md`)
- Reddit support
- Video generation
