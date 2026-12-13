#!/usr/bin/env python3
"""Regenerate specific lines ONE PER REQUEST (no batch splitting), verify each with Deepgram, retry once.

regen_lines.py <voice_dir> --ids a,b,c [--model gemini-3.8-flash-tts] [--alt gemini-3.8-flash-lite-tts] [--tries 2]
               [--language bn]

<voice_dir> holds lines.json, cast_voices.json and the <id>.wav takes.  Keeps the old take as _old/<id>.wav.
A new take is accepted only if Deepgram finds no missing script words (or fewer than the old take).  On a quota
error the remaining lines switch to --alt.  Prints a summary.  Keys: see tts.py and dg_check.py.
"""
import argparse, json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dg_check, envkeys

T = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("vdir"); ap.add_argument("--ids", required=True)
    ap.add_argument("--model", default="gemini-3.8-flash-tts"); ap.add_argument("--alt", default="gemini-3.8-flash-lite-tts")
    ap.add_argument("--tries", type=int, default=2)
    ap.add_argument("--language", default=dg_check.LANG, help="Deepgram language code and lines.json text_<lang> key (default bn)")
    a = ap.parse_args()
    dg_check.set_language(a.language)
    L = {l["id"]: l for l in json.load(open(os.path.join(a.vdir, "lines.json"), encoding="utf-8"))}
    C = json.load(open(os.path.join(a.vdir, "cast_voices.json"), encoding="utf-8"))
    os.makedirs(os.path.join(a.vdir, "_old"), exist_ok=True)
    model = a.model
    for i in a.ids.split(","):
        l = L[i]; cv = C[l["speaker"]]; cur = os.path.join(a.vdir, i + ".wav")
        text = envkeys.line_text(l, a.language)
        old_t, _ = dg_check.stt(cur)
        old_miss, _ = dg_check.diff(text, old_t, 0.6)
        best = (len(old_miss), None)
        for k in range(a.tries):
            tmp = os.path.join(a.vdir, f"_old/{i}.try{k}.wav")
            style = cv["style"] + ". " + l["style"] + ". Say every word of the text clearly, including the first and last word."
            r = subprocess.run([sys.executable, os.path.join(T, "tts.py"), "--voice", cv["voice"], "--style", style, "--text", text, "--out", tmp],
                               capture_output=True, text=True, env=dict(os.environ, TTS_MODEL=model))
            if r.returncode != 0:
                err = (r.stdout + r.stderr)[-300:]
                if ("quota" in err.lower() or "RESOURCE_EXHAUSTED" in err or "429" in err) and model != a.alt:
                    print("quota on", model, "-> switching to", a.alt, flush=True); model = a.alt; continue
                print(i, "TTS failed:", err, flush=True); continue
            t, _ = dg_check.stt(tmp); miss, extra = dg_check.diff(text, t, 0.6)
            print(f"{i} try{k} [{model}] missing={miss} extra={extra} | {t}", flush=True)
            if len(miss) < best[0] or (best[1] is None and len(miss) <= best[0]):
                best = (len(miss), tmp)
            if not miss:
                break
        if best[1]:
            if not os.path.exists(os.path.join(a.vdir, "_old", i + ".wav")):
                shutil.copy(cur, os.path.join(a.vdir, "_old", i + ".wav"))
            shutil.copy(best[1], cur)
            print(f"==> {i} replaced (missing words {len(old_miss)} -> {best[0]})", flush=True)
        else:
            print(f"==> {i} kept old take (missing {len(old_miss)})", flush=True)


if __name__ == "__main__":
    main()
