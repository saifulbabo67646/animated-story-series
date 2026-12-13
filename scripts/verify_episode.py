#!/usr/bin/env python3
"""Verify a FINISHED episode video line by line with Deepgram.

verify_episode.py <episode_dir> <video.mp4> <voice_dir> [--language bn] [--python /path/to/python]
                  [--timeline-file cuts.txt]

Gets each voice cue's time from the episode's own timeline, cuts that span from the final mix (with 0.12 s of
padding each side), transcribes it with Deepgram and diffs it against lines.json (missing / extra / repeated
words).  Prints problems with mm:ss timestamps; writes <episode_dir>/out/verify.json.

The timeline comes from `python episode.py --timeline` run inside <episode_dir> (or from --timeline-file).
Any toolkit works as long as each cue is printed on its own line in this form (absolute seconds in the film):

      12.40-  15.82  [narrator] s01_l01: any text

The interpreter for episode.py is, in order: --python, $EPISODE_PYTHON, a toolkit virtualenv found next to the
episode (<episode_dir>/../../house/.venv, <episode_dir>/../house/.venv, <episode_dir>/.venv), else this python.
"""
import argparse, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dg_check, envkeys


def find_python(ed, explicit=None):
    if explicit:
        return explicit
    if os.environ.get("EPISODE_PYTHON"):
        return os.environ["EPISODE_PYTHON"]
    for rel in (("..", "..", "house", ".venv"), ("..", "house", ".venv"), (".venv",)):
        p = os.path.abspath(os.path.join(ed, *rel, "bin", "python"))
        if os.path.exists(p):
            return p
    return sys.executable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode_dir"); ap.add_argument("video"); ap.add_argument("voice_dir")
    ap.add_argument("--language", default=dg_check.LANG, help="Deepgram language code and lines.json text_<lang> key (default bn)")
    ap.add_argument("--python", default=None, help="interpreter that runs episode.py --timeline")
    ap.add_argument("--timeline-file", default=None, help="read the timeline from this file instead of running episode.py")
    a = ap.parse_args()
    dg_check.set_language(a.language)
    ed, video, vdir = a.episode_dir, os.path.abspath(a.video), a.voice_dir
    if a.timeline_file:
        T = open(a.timeline_file, encoding="utf-8").read()
    else:
        T = subprocess.run([find_python(ed, a.python), "episode.py", "--timeline"], cwd=ed, capture_output=True, text=True, timeout=600).stdout
    L = {l["id"]: l for l in json.load(open(os.path.join(vdir, "lines.json"), encoding="utf-8"))}
    cues = [(m.group(3), float(m.group(1)), float(m.group(2))) for m in re.finditer(r"([\d.]+)-\s*([\d.]+)\s+\[[^\]]+\] (\S+?):", T)]
    tmp = tempfile.mkdtemp()
    def one(c):
        i, t0, t1 = c
        p = os.path.join(tmp, i + ".wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(max(0, t0 - 0.12)), "-to", str(t1 + 0.12), "-i", video,
                        "-vn", "-ac", "1", "-ar", "24000", p])
        t, _ = dg_check.stt(p)
        return i, t0, t
    res, bad = {}, 0
    with ThreadPoolExecutor(6) as ex:
        for i, t0, t in ex.map(one, cues):
            if i not in L: continue
            text = envkeys.line_text(L[i], a.language)
            m, x = dg_check.diff(text, t, 0.6)
            ws, hs = dg_check.norm(text), dg_check.norm(t)
            g = lambda xs: [" ".join(xs[k:k + 2]) for k in range(len(xs) - 1)]
            rep = [z for z in set(g(hs)) if g(hs).count(z) > max(1, g(ws).count(z))]
            res[i] = {"t": t0, "text": text, "heard": t, "missing": m, "extra": x, "repeat": rep}
            if m or len(x) >= 2 or rep or t == "ERR":
                bad += 1
                print(f"{int(t0 // 60)}:{t0 % 60:04.1f} {i} missing={m} extra={x} repeat={rep}\n   S: {text}\n   H: {t}", flush=True)
    os.makedirs(os.path.join(ed, "out"), exist_ok=True)
    json.dump(res, open(os.path.join(ed, "out", "verify.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(res)} cues checked, {bad} flagged; {len(L) - len(res)} script lines without a cue")


if __name__ == "__main__":
    main()
