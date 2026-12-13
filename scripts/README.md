# scripts/: voice generation, word checks, delivery checks, usage guard

Nine of these are portable copies of the tools that made the series (`tts.py`, `batch_tts.py`,
`regen_lines.py`, `dg_check.py`, `verify_episode.py`, `listen.py`, `claude_guard.py`, `ais_tts.py`, `cdp.py`).
Three are new helpers written for this skill (`envkeys.py`, `lines_check.py`, `deliver_check.sh`).
Method and reasons: `../references/voice-pipeline.md`.

Run them from anywhere: `python3 <skill>/scripts/<name>.py …`. They import each other, so keep them together.

## Dependencies

| Need | For |
|---|---|
| Python 3.10+ (standard library only) | `tts.py`, `dg_check.py`, `regen_lines.py`, `verify_episode.py`, `listen.py`, `lines_check.py`, `claude_guard.py`, `envkeys.py` |
| `numpy` | `batch_tts.py` |
| `websockets` | the browser route only (`cdp.py`, `ais_tts.py`, `batch_tts.py --backend browser`); imported when a browser session opens |
| `ffmpeg`, `ffprobe` on PATH | `batch_tts.py` (silence detection, cutting), `verify_episode.py` (cutting lines out of the film), `deliver_check.sh` |
| the toolkit's own virtualenv (ours: `house/.venv` with pycairo, numpy, Pillow, scipy) | `verify_episode.py` runs `episode.py --timeline` with it |
| `claude` CLI | `claude_guard.py` |
| bash, awk | `deliver_check.sh` |

`pip install numpy websockets` in any virtualenv covers the Python packages.

## Keys and settings

Keys are read at run time, never stored in a script and never printed. Lookup order (`envkeys.py`): the
process environment, then an env file of `NAME=value` lines: the path in `$ENV_FILE`, else `./.env` in the
current directory if it exists.

| Variable | Used by | Meaning |
|---|---|---|
| `GEMINI_API_KEY` | `tts.py`, `listen.py` | Google AI Studio key (direct route) |
| `AISTUDIO2API_BASE`, `AISTUDIO2API_KEY` | `tts.py`, `listen.py` (last resort) | a Gemini-SDK-compatible proxy; `tts.py` uses it automatically when BASE is set |
| `TTS_DIRECT=1` | `tts.py` | force Google's API even when a proxy is configured |
| `TTS_MODEL` | `tts.py` | model id (default `gemini-3.8-flash-tts`); `batch_tts.py` and `regen_lines.py` set it from `--model` |
| `DEEPGRAM_API_KEY` | `dg_check.py`, `regen_lines.py`, `verify_episode.py` | speech-to-text for the word gate |
| `DG_LANGUAGE`, `DG_MODEL` | `dg_check.py` and its users | defaults for `--language` (`bn`) and the Deepgram model (`nova-3`) |
| `LISTEN_MODELS`, `LISTEN_VERBOSE` | `listen.py` | comma-separated model chain; print which model answered |
| `CDP_PORT` | `cdp.py`, `ais_tts.py` | Chrome remote-debugging port (default 9333) |
| `EPISODE_PYTHON` | `verify_episode.py` | interpreter that runs `episode.py --timeline` |
| `GUARD_MODEL`, `GUARD_MAX` | `claude_guard.py` | model forced when the command names none (default `opus`); utilisation that stops the job (default 0.98) |
| `TARGET_LUFS`, `MAX_TP` | `deliver_check.sh` | loudness target (−16, ±1) and true-peak ceiling (−1.5) |
| `ENV_FILE` | all key users | path of the env file |

Example: `ENV_FILE=~/keys/voices.env python3 scripts/dg_check.py stories/ep01/voice`

## The scripts, in the order you use them

### `lines_check.py`: is the script ready for voices? (no network)

```
lines_check.py <lines.json> [--cast cast_voices.json] [--language bn] [--max-words 25] [--wpm 105] [--per 12] [--narrators narrator]
```
Errors on missing fields, duplicate or out-of-order ids, lines over the word limit, digits or stage
directions in the spoken text, bad `pause_after`, speakers without a voice. Prints words and lines per
speaker, narration share (`--narrators`: comma-separated speaker keys), total pauses, estimated runtime
(words ÷ wpm + pauses; on two finished episodes the film ran 35–40 s longer) and the request estimate.
Exit 1 on errors.

### `tts.py`: one request, one WAV

```
tts.py --voice <Name> --style "<direction>" --text "<spoken text>" --out line.wav
tts.py --voices
```
24 kHz mono 16-bit WAV. Use it for auditions, one-word lines and single fixes.

### `batch_tts.py`: several lines of one speaker per request, split back into `<id>.wav`

```
batch_tts.py --lines voice/lines.json --cast voice/cast_voices.json --outdir voice/
             [--model gemini-3.8-flash-lite-tts] [--speakers a,b] [--per 6] [--backend api|browser] [--redo] [--language bn]
```
Pass `--model` explicitly (the default is the Lite model, which dropped words in production) and `--per 12`
(the value every episode used). Existing `<id>.wav` are skipped, so re-running fills gaps; raw takes are kept
in `<outdir>/_batch/` and re-split without a new request; the log is `<outdir>/batch_report.json`. The split
asks `listen.py` for boundaries and snaps to silences. **Always run `dg_check.py` afterwards.**

### `dg_check.py`: the word gate

```
dg_check.py <voice_dir> [--ids a,b] [--workers 8] [--min-sim 0.6] [--language bn]
```
Transcribes every `<id>.wav` with Deepgram and diffs it word by word against `lines.json`. Prints flagged
lines (missing / extra / repeated words), writes `<voice_dir>/dgcheck.json`, ends with `FLAGGED <ids>`.
Read the flags: digits for number words, spelling variants, names and rare words are the recogniser's
mistakes, not the take's.

Languages: `bn` has full tables (number words, equivalent spellings, letter folding). `en` has number words.
For another language pass `--language <code>` (it goes to Deepgram as is) and extend `NUMBER_WORDS`,
`EQUIVALENT` and `FOLD` at the top of the file. The diff is word-based, so the language must be written with
spaces between words.

### `regen_lines.py`: remake flagged lines, one per request

```
regen_lines.py <voice_dir> --ids a,b,c [--model gemini-3.8-flash-tts] [--alt gemini-3.8-flash-lite-tts] [--tries 2] [--language bn]
```
Keeps the old take as `<voice_dir>/_old/<id>.wav`; accepts a new take only if Deepgram finds no missing words
(or fewer than before); switches to `--alt` on a quota error.

### `listen.py`: a second pair of ears for the mix (not for word accuracy)

```
listen.py clip.wav ["question"]
```
Sends a WAV / MP3 / MP4-audio clip (under about 15 MB) to a Gemini model and prints the answer. Ask about
balance, masking, clicks, whether a voice effect is intelligible, whether a child sounds like a child. It
fills in the words it expects, so it cannot prove a word was spoken.

### `verify_episode.py`: the word gate on the finished film

```
verify_episode.py <episode_dir> <video.mp4> <voice_dir> [--language bn] [--python /path/to/python] [--timeline-file cuts.txt]
```
Takes each cue's time from `python episode.py --timeline` (run inside `<episode_dir>`), cuts that span out
of the final mix, transcribes and diffs it. Writes `<episode_dir>/out/verify.json`. Catches what the voice-
folder check cannot: a take cut short by the edit, a line placed twice, an effect that buried a word.
With a toolkit of your own, print each cue as `  12.40-  15.82  [speaker] id: text`, or write those lines to
a file and pass `--timeline-file`.

### `deliver_check.sh`: measure the encoded file and make the sheet you look at

```
deliver_check.sh <video.mp4> [outdir] [sheet_every_seconds]
```
Writes `probe.txt`, `loudness.txt` (ebur128 with true peak, on the encoded file), `black.txt` (blackdetect,
≥ 1 s), `sheet.jpg` (timestamped contact sheet, default one frame per 12 s) and `<name>_preview.mp4` (854
wide, CRF 30) into `outdir` (default `<video dir>/check`). Exit 1 when loudness or true peak miss the
targets. Tested on a finished 10:16 episode: −16.1 LUFS, −2.4 dBTP, one expected black stretch at the title
card, about 75 s to run.

### `claude_guard.py`: run a headless agent without spilling into paid overage

```
claude_guard.py <run.jsonl> -- claude -p "$(cat PROMPT.md)" --model <model> --output-format stream-json --verbose …
```
Forces `--model` when the command names none, streams output to `<run.jsonl>`, and kills the job (exit 75)
when a `rate_limit_event` reports overage, a rejected status, or utilisation at or above `GUARD_MAX`. Writes
`<run.jsonl>.guard` with the reason, reset times and `session_id`; continue after the reset with
`claude -p "continue" --resume <session_id>` (again under the guard).

### `ais_tts.py`, `cdp.py`: browser fallback (free playground through a signed-in Chrome)

```
google-chrome-stable --user-data-dir=<profile dir> --remote-debugging-port=9333 https://aistudio.google.com/generate-speech
ais_tts.py --voice <Name> --style "<direction>" --text "<text>" --out x.wav
ais_tts.py --lines voice/lines.json --cast voice/cast_voices.json --outdir voice/ [--only id1,id2] [--model M] [--redo] [--language bn]
cdp.py eval '<js expression>'      cdp.py shot out.png
```
Sign in by hand once and keep the window open. The page selectors match the playground as it was when the
tool was written; when the page changes, inspect it with `cdp.py eval` / `cdp.py shot` and fix the selectors.

## What differs from the original tools

Behaviour is the same except where portability required a change:

- Keys: read through `envkeys.py` (environment, then `$ENV_FILE` or `./.env`) instead of one fixed env file;
  the Deepgram key is looked up on first use, so importing `dg_check` needs no key.
- Text field: a line's spoken text is `text`, else `text_<language>`, else `text_bn` (the originals read
  `text_bn` only). `--language` was added to `dg_check.py`, `regen_lines.py`, `verify_episode.py`,
  `batch_tts.py` and `ais_tts.py`; the default `bn` reproduces the original behaviour.
- `dg_check.py`: number-word, equivalent-spelling and folding tables are per language; for languages other
  than Bengali words are lower-cased before comparison; digits are detected in any script.
- `verify_episode.py`: arguments are parsed with argparse (same three positionals); the interpreter for
  `episode.py` is discovered instead of fixed.
- `listen.py`: the proxy fallback uses the first model of the chain; with no argument it prints usage.
- `cdp.py`: the port comes from `CDP_PORT`; `websockets` is imported when a session opens.
- `batch_tts.py`: the listener is told the language name from `--language`.

Checked offline: every script compiles; the ported word diff gives the same result as the original on all
776 stored transcripts of the eight episodes; `lines_check.py` and `deliver_check.sh` were run on real
episode files. Not run against live services in this packaging: `tts.py`, `batch_tts.py`, `regen_lines.py`,
the Deepgram call in `dg_check.py` and `verify_episode.py`, `listen.py`, the browser route, `claude_guard.py`,
and any language other than Bengali.
