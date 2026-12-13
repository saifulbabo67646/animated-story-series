#!/usr/bin/env python3
"""Verify every voice line with Deepgram speech-to-text and diff against the script, word by word.

dg_check.py <voice_dir> [--ids a,b] [--workers 8] [--min-sim 0.6] [--language bn]

<voice_dir> holds lines.json and one <id>.wav per line.  Key: DEEPGRAM_API_KEY (environment, or the env file
named by $ENV_FILE / ./.env).  Deepgram is literal (it does not 'fill in' expected words the way an LLM listener
does), so a word missing from the audio shows up as missing.  A fuzzy word match tolerates spelling variants
(বড়মামি/বড় মামি, এল/এলো).  Writes <voice_dir>/dgcheck.json and prints flagged lines; last line:
FLAGGED <ids comma-separated>.

Language: --language (or $DG_LANGUAGE) is passed to Deepgram and selects the per-language tables below
(default bn = Bengali, the language this was built for).  The model is $DG_MODEL (default nova-3).
To add a language, extend NUMBER_WORDS (number words that STT may write as digits), EQUIVALENT (spellings that
are the same word) and FOLD (script-specific letter folding).  The diff is word-based: it needs a language written
with spaces between words (not Japanese / Chinese / Thai without a tokenizer).
"""
import argparse, difflib, json, os, re, sys, time, unicodedata, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envkeys

LANG = os.environ.get("DG_LANGUAGE", "bn")
MODEL = os.environ.get("DG_MODEL", "nova-3")
_KEY = None


def set_language(lang):
    """Switch the STT language and the per-language tables (used by regen_lines.py and verify_episode.py)."""
    global LANG
    LANG = lang


def _url():
    return f"https://api.deepgram.com/v1/listen?model={MODEL}&language={LANG}&punctuate=true&numerals=false"


def stt(path):
    global _KEY
    if _KEY is None:
        _KEY = envkeys.need("DEEPGRAM_API_KEY")
    data = open(path, "rb").read()
    for att in range(5):
        try:
            req = urllib.request.Request(_url(), data=data, headers={"Authorization": f"Token {_KEY}", "Content-Type": "audio/wav"})
            d = json.load(urllib.request.urlopen(req, timeout=120))
            alt = d["results"]["channels"][0]["alternatives"][0]
            return alt["transcript"], alt.get("words", [])
        except (urllib.error.URLError, OSError) as e:
            time.sleep(3 * (att + 1))
    return "ERR", []


PUN = str.maketrans({c: " " for c in "।॥,.?!…—–-:;\"'‘’“”()[]*¿¡«»"})

# ---- per-language tables (extend these for a new language) --------------------------------------------------
# Number words the script spells out but STT may return as digits ("উনিশশো সাতানব্বই" -> "১৯৯৭"): when the
# transcript contains digits, a missing number word is not counted as missing.  Entries are in normalised form.
NUMBER_WORDS = {
    "bn": {"এক", "দুই", "দু", "তিন", "চার", "পাঁচ", "ছয", "ছ", "সাত", "আট", "নয", "দশ", "এগারো", "বারো", "তেরো", "চোদ্দো", "পনেরো",
           "ষোলো", "সতেরো", "আঠারো", "উনিশ", "কুডি", "তিরিশ", "চল্লিশ", "পঞ্চাশ", "ষাট", "সত্তর", "আশি", "নব্বই", "একশো", "শো", "হাজার",
           "উনিশশো", "তিরানব্বই", "চুরানব্বই", "পঁচানব্বই", "ছিযানব্বই", "সাতানব্বই", "আটানব্বই", "নিরানব্বই", "আটত্রিশ", "ষোলোই", "এগারোটায"},
    "en": {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
           "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty", "sixty",
           "seventy", "eighty", "ninety", "hundred", "thousand", "first", "second", "third"},
}
# Spellings that count as the same word: {variant: canonical}
EQUIVALENT = {
    "bn": {"কী": "কি"},
}
DIGW = {"০": "শূন্য", "১": "এক", "২": "দুই", "৩": "তিন", "৪": "চার", "৫": "পাঁচ", "৬": "ছয়", "৭": "সাত", "৮": "আট", "৯": "নয়"}


def _fold_bn(s):
    s = s.replace("়", "")                                    # drop the nukta, then fold the letters that carry it
    return s.replace("য়", "য").replace("ড়", "ড").replace("ঢ়", "ঢ").replace("ৎ", "ত")


# Script-specific folding applied after NFC normalisation.  Languages without an entry are lower-cased.
FOLD = {"bn": _fold_bn}


def norm(s):
    s = unicodedata.normalize("NFC", s)
    s = FOLD[LANG](s) if LANG in FOLD else s.lower()
    return [w for w in re.sub(r"\s+", " ", s.translate(PUN)).split() if w]


def sim(a, b): return difflib.SequenceMatcher(None, a, b).ratio()


def isnum(w): return bool(re.search(r"\d", w))                    # any Unicode digit (0-9, ০-৯, ...)


def diff(text, heard, ms):
    ws, hs = norm(text), norm(heard)
    eq = EQUIVALENT.get(LANG, {})
    ws = [eq.get(w, w) for w in ws]; hs = [eq.get(h, h) for h in hs]
    numw = NUMBER_WORDS.get(LANG, set())
    hj, wj = "".join(hs), "".join(ws)
    heard_has_digits = any(isnum(h) for h in hs)
    miss = [w for w in ws if w not in hj and not any(sim(w, h) >= ms for h in hs)
            and not (heard_has_digits and (w in numw or any(w.startswith(n) for n in numw)))]
    extra = [h for h in hs if h not in wj and not any(sim(h, w) >= ms for w in ws) and not isnum(h)]
    return miss, extra


def repeated(text, heard):
    """n-grams heard more often than the script has them (a phrase said twice), or far too many words."""
    ws, hs = norm(text), norm(heard)
    grams = lambda xs, n: [" ".join(xs[i:i + n]) for i in range(len(xs) - n + 1)]
    for n in (3, 2):
        hg, wg = grams(hs, n), grams(ws, n)
        rep = [g for g in set(hg) if hg.count(g) > max(1, wg.count(g))]
        if rep: return rep
    return [] if len(hs) <= len(ws) * 1.25 + 1 else ["(too many words)"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("vdir"); ap.add_argument("--ids", default="")
    ap.add_argument("--workers", type=int, default=8); ap.add_argument("--min-sim", type=float, default=0.6)
    ap.add_argument("--language", default=LANG, help="Deepgram language code and table key (default bn)")
    a = ap.parse_args()
    set_language(a.language)
    L = json.load(open(os.path.join(a.vdir, "lines.json"), encoding="utf-8"))
    if a.ids: L = [l for l in L if l["id"] in a.ids.split(",")]
    outp = os.path.join(a.vdir, "dgcheck.json")
    res = json.load(open(outp, encoding="utf-8")) if os.path.exists(outp) else {}
    def one(l):
        t, w = stt(os.path.join(a.vdir, l["id"] + ".wav"))
        return l, t, w
    with ThreadPoolExecutor(a.workers) as ex:
        for l, heard, wds in ex.map(one, L):
            text = envkeys.line_text(l, LANG)
            miss, extra = diff(text, heard, a.min_sim)
            # leading/trailing word cut: first/last script word missing is the classic split error
            ws = norm(text)
            edge = bool(ws) and (ws[0] in miss or ws[-1] in miss)
            res[l["id"]] = {"speaker": l["speaker"], "text": text, "heard": heard, "missing": miss, "extra": extra,
                            "edge_cut": edge, "words": [(x.get("word"), round(x.get("start", 0), 2), round(x.get("end", 0), 2), round(x.get("confidence", 0), 2)) for x in wds]}
    json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    flagged = []
    for l in L:
        v = res[l["id"]]
        v["repeat"] = repeated(v["text"], v["heard"])
        if v["missing"] or len(v["extra"]) >= 2 or v["repeat"] or v["heard"] == "ERR":
            flagged.append(l["id"])
            print(f"{l['id']} [{v['speaker']}] missing={v['missing']} extra={v['extra']} repeat={v['repeat']}\n   S: {v['text']}\n   H: {v['heard']}")
    print(f"{len(L)} checked, {len(flagged)} flagged")
    print("FLAGGED " + ",".join(flagged))


if __name__ == "__main__":
    main()
