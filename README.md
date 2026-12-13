# animated-story-series

A Claude Code skill: the production pipeline for narrated / voiced animated story videos made in code — from a single Short or episode to a whole series or channel, in any style (horror, folk tale, comedy, kids, history; flat vector, paper cut-out, ink, anime-ish, chibi, silhouette).

It covers the series bible, script and `lines.json`, character design and consistency (model sheets, turnarounds, expressions, poses, lip-sync), the reusable animation toolkit, TTS voices with a word-accuracy gate (Deepgram), rendering, delivery checks, YouTube packaging, and running one coding agent per episode with a usage guard.

Distilled from making an 8-episode Bengali horror-cartoon season (9.5–12 min episodes, 1280x720).

## Install

```bash
git clone https://github.com/saifulbabo67646/animated-story-series ~/.claude/skills/animated-story-series
```

Works best together with a general "how to make a film" skill (e.g. `make-the-film`). See `SKILL.md` → "With make-the-film".

## Requirements

- Claude Code
- `ffmpeg`; Python 3 with `numpy`, `websockets` (scripts) and, for the drawing toolkit you build, `pycairo`, `Pillow`, `scipy`
- Fonts for your language (e.g. Noto Sans Bengali)
- Keys via environment variables or an env file (`ENV_FILE`): `GEMINI_API_KEY` (or `AISTUDIO2API_BASE` + `AISTUDIO2API_KEY` for a proxy), `DEEPGRAM_API_KEY`

See `scripts/README.md` for the tools and their flags.

## Layout

- `SKILL.md` — the workflow (start here)
- `references/` — character consistency, voice pipeline, toolkit architecture, series & channel
- `templates/` — episode brief, series bible, lines schema/example, cast voices, character spec, YouTube text
- `scripts/` — TTS, batching, Deepgram word checks, final-video verification, delivery check, usage guard

## Starter animation toolkit

The toolkit used for the original series lives in its own repo: **[bhuter-golpo-house-kit](https://github.com/saifulbabo67646/bhuter-golpo-house-kit)** (Python + cairo, 2-D vector, full-body rigs in every view, lip-sync, sets, lighting, synth sound, shot-list renderer). Clone it and copy (or symlink) its `house/` folder next to your episode folders, or use `references/toolkit-architecture.md` to build or adapt one for a different look.
