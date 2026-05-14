# Setup Guide

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) installed
- Accounts on: Postiz, Google AI Studio, Anthropic

---

## 1. Install dependencies

```bash
cd E:\Claude-code\SM-Post-Automation
uv sync
```

---

## 2. API Keys

Copy `.env.example` to `.env` and fill in every value.

### Anthropic API Key
1. Go to https://console.anthropic.com
2. Settings → API Keys → Create Key
3. Paste into `ANTHROPIC_API_KEY=`

### Google AI Studio API Key (for Gemini Imagen)
1. Go to https://aistudio.google.com — sign in with kelide1996@gmail.com
2. Click "Get API Key" → Create API key
3. Paste into `GOOGLE_API_KEY=`

> Note: Imagen 3 image generation requires a project with billing enabled on Google Cloud, even if you're on the free tier. Go to https://console.cloud.google.com, create a project, link a billing account (free tier available), then generate your API key from AI Studio linked to that project.

### Postiz API Key (cloud — 7-day free trial)
1. Sign up at https://postiz.com
2. Dashboard → Settings → API Key → Generate
3. Paste into `POSTIZ_API_KEY=`

---

## 3. Connect X and Instagram in Postiz

1. In Postiz dashboard → Integrations → Add Integration
2. Connect your X account → note the **Integration ID** from the URL or API response
3. Connect your Instagram account → note its **Integration ID**
4. Paste both into `.env`:
   ```
   POSTIZ_X_INTEGRATION_ID=<id>
   POSTIZ_IG_INTEGRATION_ID=<id>
   ```

> To find Integration IDs: after connecting, call `GET /integrations` via the Postiz API or check the network tab in your browser while on the Integrations page.

---

## 4. First run

```bash
uv run python main.py https://youtu.be/<video-id>
```

For a dry run without scheduling:
```bash
uv run python main.py https://youtu.be/<video-id> --no-images
```

---

## 5. Migrate to self-hosted Postiz (after free trial)

Self-hosting is free and gives you full control. Do this before your 7-day trial ends.

### Requirements
- Docker Desktop installed
- 4GB+ RAM

### Steps

```bash
# Clone Postiz
git clone https://github.com/gitroomhq/postiz-app.git
cd postiz-app

# Copy env template
cp .env.example .env
# Edit .env — set MAIN_URL, DATABASE_URL, REDIS_URL, JWT_SECRET, etc.

# Start
docker compose up -d
```

Postiz will run at `http://localhost:3000`.

### Update your .env in this project

```
POSTIZ_BASE_URL=http://localhost:3000/public/v1
```

Everything else (API key, integration IDs) stays the same — just re-create them inside your self-hosted instance.

---

## Troubleshooting

**`TranscriptsDisabled` on YouTube URL** — the video has captions disabled. Use `--no-images` first to test, and paste the transcript manually when prompted.

**`imagen-3.0-generate-002` quota error** — Imagen 3 has per-minute rate limits on free tier. Wait 60 seconds and retry.

**Postiz 401** — API key is wrong or expired. Regenerate in Postiz dashboard.

**Postiz integration ID not found** — call `GET https://api.postiz.com/public/v1/integrations` with your API key to list connected accounts and their IDs.
