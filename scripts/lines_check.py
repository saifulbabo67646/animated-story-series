#!/usr/bin/env python3
"""Validate a lines.json against the script contract and estimate the runtime.  No network, no keys.

lines_check.py <lines.json> [--cast cast_voices.json] [--language bn] [--max-words 25] [--wpm 105] [--per 12]

Checks (ERROR = fix before generating voices, WARN = look at it):
  * every line has id, speaker and the spoken text (`text`, or `text_<language>`); ids are unique
  * ids are in sorted (= play) order
  * no line is longer than --max-words words (TTS reads line by line; long lines get garbled or cut)
  * no digits in the spoken text (write numbers and years as words: TTS reads digits unpredictably and the
    speech-to-text check cannot compare them)
  * stage directions left in the spoken text: (...), [...], *...*  (anything in the text is read aloud)
  * pause_after is a number between 0 and 5
  * with --cast: every speaker has a voice and a style

Prints words and lines per speaker, the narration share, total pauses, an estimated runtime and the number of
TTS requests a batched run needs at --per lines per request (one-word lines count as single requests).

Runtime estimate = words / wpm + sum of pause_after.  --wpm is the whole-film figure, pauses inside lines
included (105 was the planning figure for Bengali narration; the finished films ran slower - see SKILL.md).
"""
import argparse, json, math, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envkeys


def words(text):
    return [w for w in re.split(r"\s+", text.strip()) if re.search(r"\w", w)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lines"); ap.add_argument("--cast"); ap.add_argument("--language", default="bn")
    ap.add_argument("--max-words", type=int, default=25); ap.add_argument("--wpm", type=float, default=105.0)
    ap.add_argument("--per", type=int, default=12); ap.add_argument("--narrators", default="narrator")
    a = ap.parse_args()
    L = json.load(open(a.lines, encoding="utf-8"))
    cast = json.load(open(a.cast, encoding="utf-8")) if a.cast else None
    err, warn = [], []
    seen, ids = set(), []
    by = {}
    pauses = 0.0
    for n, l in enumerate(L):
        i = l.get("id")
        if not i or not l.get("speaker"):
            err.append(f"line #{n}: needs 'id' and 'speaker'"); continue
        if i in seen:
            err.append(f"{i}: duplicate id")
        seen.add(i); ids.append(i)
        try:
            text = envkeys.line_text(l, a.language)
        except KeyError as e:
            err.append(str(e)); continue
        ws = words(text)
        by.setdefault(l["speaker"], []).append(len(ws))
        if len(ws) > a.max_words:
            err.append(f"{i}: {len(ws)} words (max {a.max_words}) - split the line")
        if re.search(r"\d", text):
            err.append(f"{i}: digits in the spoken text - write the number in words: {text}")
        if re.search(r"\([^)]*\)|\[[^\]]*\]|\*[^*]+\*", text):
            warn.append(f"{i}: looks like a stage direction inside the spoken text (it will be read aloud): {text}")
        if not l.get("style"):
            warn.append(f"{i}: no 'style' (delivery direction)")
        p = l.get("pause_after", 0.35)
        if not isinstance(p, (int, float)) or not 0 <= p <= 5:
            err.append(f"{i}: pause_after must be a number of seconds between 0 and 5")
        else:
            pauses += p
        if cast is not None and l["speaker"] not in cast:
            err.append(f"{i}: speaker '{l['speaker']}' is not in the cast file")
    if ids != sorted(ids):
        k = next(j for j in range(len(ids)) if ids[j] != sorted(ids)[j])
        warn.append(f"ids are not in sorted order from {ids[k]} on (ids should sort in play order)")
    if cast:
        for sp, cv in cast.items():
            if not cv.get("voice") or not cv.get("style"):
                err.append(f"cast '{sp}': needs 'voice' and 'style'")
    total = sum(sum(v) for v in by.values())
    narr = set(a.narrators.split(","))
    print(f"{len(L)} lines, {total} spoken words, {len(by)} speakers")
    reqs = 0
    for sp, v in sorted(by.items(), key=lambda kv: -sum(kv[1])):
        short = sum(1 for x in v if x <= 1)
        r = math.ceil((len(v) - short) / a.per) + short
        reqs += r
        print(f"  {sp:14s} {len(v):3d} lines {sum(v):5d} words  longest {max(v):2d}  one-word lines {short}  ~{r} requests")
    if total:
        print(f"narration share: {100 * sum(sum(v) for s, v in by.items() if s in narr) / total:.0f} %")
    est = total / a.wpm * 60 + pauses
    print(f"pauses after lines: {pauses:.0f} s")
    print(f"estimated runtime: {int(est // 60)}:{int(est % 60):02d}  ({total} words at {a.wpm:g} wpm + pauses; cards, holds and silent action come on top)")
    print(f"TTS requests at {a.per} lines per request: ~{reqs} (+ fixes; budget about 1.7x)")
    for w in warn: print("WARN ", w)
    for e in err: print("ERROR", e)
    print(f"{len(err)} errors, {len(warn)} warnings")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
