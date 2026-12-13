#!/usr/bin/env python3
"""Let an agent 'hear' audio: sends a WAV/MP3/MP4-audio clip to Gemini and prints its answer.

Usage: listen.py clip.wav ["question"]
Default question: transcribe exactly + describe voice/mix.  Key: GEMINI_API_KEY (environment, or the env file
named by $ENV_FILE / ./.env); never printed.
Clips over ~15 MB: cut or downsample first (ffmpeg -ac 1 -ar 16000 out.wav).
The free tier is ~20 requests/day PER MODEL, so on a daily-quota 429 it falls through a chain of
audio-capable models (override with LISTEN_MODELS="m1,m2").  Per-minute 429s are retried.
Last resort when every model is out of quota: the proxy in AISTUDIO2API_BASE / AISTUDIO2API_KEY, if set.

This is a fallible critic.  Use it for mix character, masking and clicks - NOT to prove that every scripted word
was spoken (it fills in the words it expects; use dg_check.py / verify_episode.py for that).
"""
import base64, json, mimetypes, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envkeys

MODELS = os.environ.get("LISTEN_MODELS", "gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,"
                        "gemini-3-flash-preview,gemini-2.5-flash,gemini-3.5-flash-lite,gemini-3.1-flash-lite").split(",")
if len(sys.argv) < 2:
    sys.exit(__doc__)
k = envkeys.need("GEMINI_API_KEY")
path = sys.argv[1]
q = sys.argv[2] if len(sys.argv) > 2 else ("Transcribe all speech exactly in its original language with rough timestamps. "
     "Then describe each voice (gender, age, character, emotion), whether speech is clear over the music, "
     "any mispronunciations, clipping, or awkward gaps.")
mime = mimetypes.guess_type(path)[0] or "audio/wav"
body = json.dumps({"contents": [{"parts": [{"inlineData": {"mimeType": mime, "data": base64.b64encode(open(path, "rb").read()).decode()}}, {"text": q}]}]}).encode()


def ask(model):
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 data=body, headers={"Content-Type": "application/json", "x-goog-api-key": k})
    for attempt in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=300))
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:800]
            if e.code == 429 and ("per day" in msg.lower() or "PerDay" in msg):
                return None  # daily quota gone for this model -> next model
            if e.code in (429, 500, 503) and attempt < 4:
                time.sleep(15 * (attempt + 1)); continue
            if e.code in (400, 404):
                return None
            sys.exit(f"HTTP {e.code}: {msg[:400]}")
        except (urllib.error.URLError, OSError):  # network blips (Errno 22/101)
            if attempt < 4:
                time.sleep(10 * (attempt + 1)); continue
            sys.exit("network error")
    return None


for m in MODELS:
    d = ask(m.strip())
    if d:
        print("".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]))
        if os.environ.get("LISTEN_VERBOSE"):
            print(f"[model {m}]", file=sys.stderr)
        break
else:
    # last resort: a Gemini-compatible proxy with its own quota
    base, pk = envkeys.get("AISTUDIO2API_BASE"), envkeys.get("AISTUDIO2API_KEY")
    if not base:
        sys.exit("all listen models out of daily quota")
    req = urllib.request.Request(f"{base.rstrip('/')}/v1beta/models/{MODELS[0].strip()}:generateContent",
                                 data=body, headers={"Content-Type": "application/json", "x-goog-api-key": pk})
    d = json.load(urllib.request.urlopen(req, timeout=400))
    print("".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]))
