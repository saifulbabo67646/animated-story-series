#!/usr/bin/env python3
"""Batch TTS: several lines of ONE speaker per request, then split the audio back into per-line WAVs.

Why: free TTS quota is counted per request per day (a playground model allows only ~25).  Batching lines cuts a
110-line episode to ~10-20 requests.

  batch_tts.py --lines voice/lines.json --cast voice/cast_voices.json --outdir voice/ --model gemini-3.8-flash-tts \
               [--speakers narrator,thakuma] [--per 6] [--backend api|browser] [--redo] [--language bn]

Existing <id>.wav files are skipped (unless --redo), so re-running fills gaps.  An existing raw batch take in
<outdir>/_batch/ is re-split, not regenerated.

Splitting: the LLM listener (listen.py) is asked for each line's start/end; each cut snaps to the nearest silence
(ffmpeg silencedetect).  If that fails, a DP picks N-1 silences in order, scoring long silences near the boundary
expected from each line's share of characters ("silence-dp (unverified)").  Segments get 0.08 s padding and a short
fade.  Lines the listener marks absent, or that come out too short for their text, are deleted so the next run
remakes them.  Each batch is logged in <outdir>/batch_report.json (durations, suspects, cuts).

ALWAYS run dg_check.py on the result: batch takes shift first/last words into the neighbouring line.
"""
import argparse, asyncio, json, os, re, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdp import session
import ais_tts, envkeys

SR = 24000
LANG = "bn"


def text_of(l):
    return envkeys.line_text(l, LANG)


def silences(path, noise="-38dB", d=0.28):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"silencedetect=n={noise}:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(st, en))


def read(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16), w.getframerate()


def write(path, a, sr):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.astype(np.int16).tobytes())


def split_points(sil, total, weights):
    """choose len(weights)-1 silences (in order) near expected cumulative boundaries."""
    n = len(weights)
    if n == 1: return []
    # speech region: drop leading/trailing silence
    lead = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    tail = sil[-1][0] if sil and sil[-1][1] > total - 0.05 else total
    inner = [s for s in sil if s[0] > lead + 0.2 and s[1] < tail - 0.2]
    if len(inner) < n - 1: return None
    cum = np.cumsum(weights)[:-1] / sum(weights)
    exp = lead + cum * (tail - lead)
    span = tail - lead
    m = len(inner)
    NEG = -1e9
    dp = np.full((n, m + 1), NEG); bk = np.zeros((n, m + 1), dtype=int)
    def score(k, j):
        s0, s1 = inner[j]; mid = (s0 + s1) / 2
        return 3.0 * min(s1 - s0, 2.0) - 6.0 * abs(mid - exp[k]) / span * n
    for j in range(m): dp[0][j] = score(0, j)
    for k in range(1, n - 1):
        best, bi = NEG, -1
        for j in range(m):
            if j > 0 and dp[k - 1][j - 1] > best: best, bi = dp[k - 1][j - 1], j - 1
            if bi >= 0: dp[k][j] = best + score(k, j); bk[k][j] = bi
    k = n - 2; j = int(np.argmax(dp[k][:m])); pts = []
    while k >= 0:
        pts.append(inner[j]); j = bk[k][j]; k -= 1
    return pts[::-1]


LAST_PRESENT = None


def llm_boundaries(raw, grp):
    """Ask Gemini (listen.py model chain) where each line starts/ends; returns list of (start,end) or None."""
    listing = "\n".join(f"{k+1}. {text_of(l)}" for k, l in enumerate(grp))
    q = (f"This audio is one speaker reading these numbered {envkeys.lang_name(LANG)} lines in order:\n" + listing +
         "\n\nFor each numbered line give the time in seconds where its first word starts and its last word ends. "
         "Pauses inside a line belong to that line. Reply with JSON only: "
         '[{"n":1,"present":true,"start":0.0,"end":0.0}, ...] with exactly ' + str(len(grp)) + " entries, times to 0.01 s. If a line was skipped or not spoken, set present to false.")
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "listen.py"), raw, q],
                       capture_output=True, text=True, timeout=400)
    m = re.search(r"\[.*\]", r.stdout, re.S)
    if not m: return None
    try:
        arr = json.loads(m.group(0))
        arr = sorted(arr, key=lambda x: x["n"])
        if len(arr) != len(grp): return None
        global LAST_PRESENT
        LAST_PRESENT = [bool(x.get("present", True)) for x in arr]
        return [(float(x["start"]), float(x["end"])) for x in arr]
    except Exception:
        return None


def snap_cuts(bounds, sil, total):
    """cut between line k and k+1 = silence nearest to the gap (end_k .. start_k+1); fallback gap midpoint."""
    cuts = [0.0]
    for k in range(len(bounds) - 1):
        g0, g1 = bounds[k][1], bounds[k + 1][0]
        gm = (g0 + g1) / 2
        best = None
        for s0, s1 in sil:
            if s1 < cuts[-1] + 0.15: continue
            d = 0 if s0 - 0.3 <= gm <= s1 + 0.3 else min(abs(gm - s0), abs(gm - s1))
            if d < 0.9 and (best is None or d < best[0] or (d == best[0] and s1 - s0 > best[2])):
                best = (d, (s0 + s1) / 2, s1 - s0)
        cuts.append(best[1] if best else gm)
    cuts.append(total)
    return cuts


async def run(a):
    global LANG
    LANG = a.language
    lines = json.load(open(a.lines, encoding="utf-8")); cast = json.load(open(a.cast, encoding="utf-8"))
    sp_filter = set(filter(None, a.speakers.split(",")))
    os.makedirs(a.outdir, exist_ok=True)
    rep_p = os.path.join(a.outdir, "batch_report.json")
    report = json.load(open(rep_p, encoding="utf-8")) if os.path.exists(rep_p) else {}
    todo = [l for l in lines if (not sp_filter or l["speaker"] in sp_filter)
            and (a.redo or not os.path.exists(os.path.join(a.outdir, l["id"] + ".wav")))]
    by = {}
    for l in todo: by.setdefault(l["speaker"], []).append(l)
    async def go(c):
        for sp, ls in by.items():
            cv = cast[sp]
            queue = [ls[i:i + a.per] for i in range(0, len(ls), a.per)]
            while queue:
                grp = queue.pop(0)
                text = "\n\n".join(text_of(l) for l in grp)
                moods = " / ".join(f"{k+1}: {l['style']}" for k, l in enumerate(grp))
                style = (f"{cv['style']}. Read each paragraph as a separate line with its own delivery "
                         f"({moods}). Leave a clear silence of about two seconds between paragraphs.")
                raw = os.path.join(a.outdir, "_batch", f"{grp[0]['id']}__{grp[-1]['id']}.wav")
                os.makedirs(os.path.dirname(raw), exist_ok=True)
                ok = os.path.exists(raw)  # reuse an existing batch take (re-split only)
                for attempt in range(2):
                    if ok: break
                    try:
                        if a.backend == "api":
                            env = dict(os.environ, TTS_MODEL=a.model)
                            r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts.py"),
                                                "--voice", cv["voice"], "--style", style[:1800], "--text", text, "--out", raw],
                                               capture_output=True, text=True, timeout=400, env=env)
                            if r.returncode != 0 or not os.path.exists(raw):
                                err = (r.stdout + r.stderr)[-300:]
                                if "quota" in err.lower() or "RESOURCE_EXHAUSTED" in err: raise ais_tts.QuotaError(err)
                                raise RuntimeError(err)
                        else:
                            await ais_tts.gen(c, cv["voice"], style[:1800], text, raw, a.model)
                        ok = True
                    except ais_tts.QuotaError as e:
                        print("QUOTA", e, flush=True); return
                    except Exception as e:
                        print("retry", str(e)[:200], flush=True)
                        if c: await ais_tts.esc(c)
                        await asyncio.sleep(10)
                if not ok:
                    # "audio stream could not be completed" usually means the batch is too long: halve it
                    if len(grp) > 1:
                        h = len(grp) // 2
                        queue[:0] = [grp[:h], grp[h:]]
                        print("halving", grp[0]["id"], len(grp), flush=True)
                    else:
                        print("FAILED line", grp[0]["id"], flush=True)
                    continue
                audio, sr = read(raw); total = len(audio) / sr
                w = [max(len(text_of(l)), 4) for l in grp]
                sil = silences(raw, "-38dB", 0.2)
                bounds = llm_boundaries(raw, grp) if len(grp) > 1 else [(0, total)]
                if bounds:
                    cuts = snap_cuts(bounds, sil, total); how = "llm"
                else:
                    pts = None
                    for noise, d in (("-38dB", 0.28), ("-34dB", 0.22), ("-30dB", 0.18)):
                        pts = split_points(silences(raw, noise, d), total, w)
                        if pts is not None: break
                    if pts is None:
                        print("SPLIT FAILED", raw, flush=True); report[grp[0]["id"]] = {"raw": raw, "status": "split_failed"}; continue
                    cuts = [0.0] + [(s0 + s1) / 2 for s0, s1 in pts] + [total]; how = "silence-dp (unverified)"
                durs = []
                for k, l in enumerate(grp):
                    s, e = cuts[k], cuts[k + 1]
                    seg = audio[int(s * sr):int(e * sr)].astype(np.float32)
                    # trim silence edges, keep 80 ms padding, fade
                    env = np.abs(seg) > 400
                    if env.any():
                        i0 = max(0, np.argmax(env) - int(0.08 * sr)); i1 = min(len(seg), len(env) - np.argmax(env[::-1]) + int(0.12 * sr))
                        seg = seg[i0:i1]
                    f = min(int(0.01 * sr), len(seg) // 4)
                    if f: seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
                    write(os.path.join(a.outdir, l["id"] + ".wav"), seg, sr)
                    durs.append(round(len(seg) / sr, 2))
                missing = []
                for k, (l, d) in enumerate(zip(grp, durs)):
                    absent = (how == "llm" and LAST_PRESENT and not LAST_PRESENT[k]) or d < 0.035 * len(text_of(l))
                    if absent:
                        missing.append(l["id"]); os.remove(os.path.join(a.outdir, l["id"] + ".wav"))
                if missing:
                    print("  MISSING (dropped, rerun to regenerate):", missing, flush=True)
                rates = [len(text_of(l)) / max(d, 0.1) for l, d in zip(grp, durs)]
                med = float(np.median(rates))
                odd = [l["id"] for l, r in zip(grp, rates) if r > med * 1.8 or r < med / 1.8]
                report[grp[0]["id"]] = {"raw": raw, "ids": [l["id"] for l in grp], "durs": durs, "suspect": odd, "model": a.model, "split": how, "missing": missing, "cuts": [round(x, 2) for x in cuts]}
                json.dump(report, open(rep_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(f"{sp} {grp[0]['id']}..{grp[-1]['id']} {len(grp)} lines {total:.1f}s durs={durs} suspect={odd} split={how}", flush=True)
    if a.backend == "api":
        await go(None)
    else:
        await session(go)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", required=True); ap.add_argument("--cast", required=True); ap.add_argument("--outdir", required=True)
    ap.add_argument("--model", default="gemini-3.8-flash-lite-tts"); ap.add_argument("--speakers", default="")
    ap.add_argument("--per", type=int, default=6); ap.add_argument("--backend", choices=["api", "browser"], default="api"); ap.add_argument("--redo", action="store_true")
    ap.add_argument("--language", default="bn", help="language code: picks text_<lang> when a line has no 'text', and names the language to the listener")
    asyncio.run(run(ap.parse_args()))
