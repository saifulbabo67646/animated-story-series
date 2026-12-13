#!/usr/bin/env python3
"""Gemini TTS helper: one request -> one WAV.

Usage:
  tts.py --voice Puck --style "sly, playful, old Bengali storyteller" --text "মহারাজ!" --out line.wav
  tts.py --voices          # list prebuilt voices
Output: 24 kHz mono 16-bit WAV. Never prints the key.

Settings (environment, or the env file named by $ENV_FILE / ./.env - see envkeys.py):
  GEMINI_API_KEY                        Google AI Studio key (direct route)
  AISTUDIO2API_BASE / AISTUDIO2API_KEY  a Gemini-SDK-compatible proxy; used automatically when BASE is set
  TTS_DIRECT=1                          force Google's API even when a proxy is configured
  TTS_MODEL                             model id (default gemini-3.8-flash-tts)
"""
import argparse, base64, json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envkeys

# Proxy route: a Gemini-SDK-compatible endpoint (e.g. AIStudio2API over AI Studio playground accounts).
_proxy = None if os.environ.get("TTS_DIRECT") else envkeys.get("AISTUDIO2API_BASE")
BASE = (_proxy.rstrip("/") + "/v1beta") if _proxy else "https://generativelanguage.googleapis.com/v1beta"
MODEL = os.environ.get("TTS_MODEL", "gemini-3.8-flash-tts")


def key():
    return envkeys.need("AISTUDIO2API_KEY") if _proxy else envkeys.need("GEMINI_API_KEY")


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key()})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:600]
            if e.code in (429, 500, 503) and attempt < 5:
                time.sleep(15 * (attempt + 1)); continue
            sys.exit(f"HTTP {e.code}: {msg}")
        except (urllib.error.URLError, OSError) as e:  # transient network blips (VPN flapping: Errno 22/101)
            if attempt < 5:
                time.sleep(10 * (attempt + 1)); continue
            sys.exit(f"network: {e}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="Puck")
    ap.add_argument("--style", default="")
    ap.add_argument("--text")
    ap.add_argument("--out")
    ap.add_argument("--voices", action="store_true")
    a = ap.parse_args()
    if a.voices:
        d = call(f"{BASE}/voices")
        for v in d.get("voices", []):
            print(f"{v.get('display_name')}: {v.get('gender')}, pitch {v.get('pitch')}, {v.get('language_code')} {v.get('accent')}, {v.get('persona')} - {v.get('description')}")
        return
    part = {"text": a.text}
    if a.style:
        part["speech_metadata"] = {"style": a.style}
    body = {"contents": [{"role": "user", "parts": [part]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": a.voice}}}}}
    d = call(f"{BASE}/models/{MODEL}:generateContent", body)
    try:
        inl = d["candidates"][0]["content"]["parts"][0]["inlineData"]
    except Exception:
        sys.exit("unexpected response: " + json.dumps(d)[:600])
    data = base64.b64decode(inl["data"])
    mime = inl.get("mimeType", "")
    if not data[:4] == b"RIFF":  # raw PCM fallback
        import wave
        with wave.open(a.out, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(data)
    else:
        open(a.out, "wb").write(data)
    print(f"wrote {a.out} ({mime}, {len(data)} bytes)")


if __name__ == "__main__":
    main()
