# Voice pipeline: routes, casting, batching, the word gate, mixing

Everything here was learned making eight ~10-minute Bengali episodes with Gemini TTS (about 95–110 lines and
6–7 voices per episode). Model names, quotas and page selectors are **as observed in that production** and
will age; the method (contract → cast → batch → literal word check → fix one line at a time → verify the final
file) does not. Statements marked [general] are recommendations not tested there.

Scripts are in `../scripts/` (usage in `../scripts/README.md`).

## 1. The contract

Picture and voice meet in three files inside one voice folder per episode:

```
voice/lines.json         every spoken line, in play order (schema: templates/lines.schema.json)
voice/cast_voices.json   speaker -> {voice, style}   (template: templates/cast_voices.example.json)
voice/<id>.wav           one take per line; any sample rate, mono or stereo
```

Any TTS provider or a human actor can fill `voice/<id>.wav`; the QA gate below does not care where a take came
from. Build the picture against `lines.json` before the WAVs exist (the kit estimates durations) and let shot
lengths re-fit when takes arrive.

`lines.json` rules and why:

- `text` holds **only the words to be spoken**. Anything else in it is read aloud. Delivery goes in `style`.
- ≤ 25 words per line: long lines get garbled or cut, and one line = one subtitle.
- Numbers and years written as words: TTS reads digits unpredictably and STT cannot compare them.
- `…` marks a held pause inside a line; `pause_after` (seconds) is the gap before the next line.
- Ids sort in play order (`s03_l02` = scene 3, line 2), so files, logs and timelines line up.
- One-word lines (a number, a name) are welcome dramatically but are the most error-prone to generate.

Validate before spending quota: `python scripts/lines_check.py voice/lines.json --cast voice/cast_voices.json`.

## 2. Choosing a route

In the order we preferred them (cheapest that works first):

| Route | How | Observed limits |
|---|---|---|
| **Gemini-compatible proxy** over AI Studio playground accounts (`AISTUDIO2API_BASE`, `AISTUDIO2API_KEY`) | `tts.py` uses it automatically when the base is set; `batch_tts.py --backend api` (default) | ~25–30 TTS requests per day **per TTS model**; check it is up first (`curl $BASE/v1/models -H "Authorization: Bearer $KEY"`); a LAN proxy's address can change |
| **Playground in a real browser over CDP** | `batch_tts.py --backend browser`, `ais_tts.py`, `cdp.py` | same playground quota; Google refuses sign-in from automation browsers, so start a normal Chrome with `--remote-debugging-port=9333` and a dedicated `--user-data-dir`, and have the user sign in by hand once |
| **Google API key** (`GEMINI_API_KEY`, `TTS_DIRECT=1`) | `tts.py` direct | free tier about 10 TTS requests per day; a paid key removes the limit |
| Another provider / human recording [general] | write your own generator that fills `voice/<id>.wav` | the reference channel we studied used ElevenLabs |

Rules that hold on every free route:

- **Quota is per model per day, and failed requests count.** Count requests before auditions and batches and
  state the budget in the brief. Never assume "playground = unlimited".
- **A network error is not a quota error.** Retry in the foreground; the scripts already retry 429/500/503
  and network blips. Do not fall back to subtitles-only because of one failed call.
- When a model's quota is gone: say so, note the reset, keep building picture with placeholder durations.
- Keys are read at run time from the environment or the file named by `ENV_FILE`. Never print or embed one;
  if the user offers a key, have them put it in the env file themselves.

## 3. Writing a request

- Start every speaker's base style with **age, voice and accent**, then character: "a frail 70-year-old …
  village grandmother, thin dry aged voice, slow, slightly trembling, … native colloquial West Bengal
  Bengali". A vague style leaves every voice sounding 30–45.
- The line's own `style` adds the moment: "almost a whisper", "the hook line; long held pause before the last
  word".
- Say "hushed", not "whisper": whisper styles hurt clarity.
- Inline tags such as `<sigh>` or `<short pause>` are allowed in the text; stage directions are not.
- Religious recitation: do not synthesise scripture recitation; show such text on screen instead (see
  `series-and-channel.md`).

## 4. Casting, and fixed channel voices

**Audition** 2–4 candidate voices per new role on that speaker's **longest** line (one-word lines tell you
nothing). Judge them with `listen.py` in parallel (a thread pool that caches answers to JSON; a sequential
loop over 15 files overruns a tool timeout), asking for "apparent age and gender; native speaker?; naturalness
1–10, be critical". Where two candidates are close, measure something: the female narrator was picked from
three partly because her median pitch was lowest (166 Hz against 183 and 197), which read as the most mature.

**Keep a channel voice table** (ours: `research/CHANNEL_VOICES.md`): role → voice → since which episode →
direction notes and mix FX. Recurring roles keep their voice for the whole series ("reuse these so the channel
sounds like one storyteller's world; put the age/character in the `style` text"). New picks for recurring
types are appended as they are made. Example rows from the production:

| Role | Voice | Notes |
|---|---|---|
| Male narrator (adult storyteller, 40s) | Charon | deep, warm, intimate; hushes instead of raising the voice |
| Female narrator (~40) | Aoede | chosen from a 3-way audition on one line |
| Elder woman (68–72) | Gacrux | direct the age and frailty in `style` |
| Elder man (70s) | Algenib | gravelly, slow, tender |
| Gentle ghost | Umbriel | very quiet and close; `hollow_soft` in the mix |
| Children | girls: Achernar / Vindemiatrix / Zephyr; small boys: Achernar or Puck; boy of 11: Leda | one child voice per character inside an episode |

Casting facts that cost us time:

- There were **no boy voices**: male voices sound like ~30-year-old men on longer lines. Cast young female
  voices for boys, as dubbed cartoons do; an adult-sounding "ghost boy" was acceptable only under ghost FX.
- The automatic listener repeatedly heard one boy-cast voice as a woman. It is a critic, not a judge.
- A voice that fails one role can serve another (one failed as an elder, later became the young-wife voice).
- **One model per speaker within an episode.** The same voice name on another model sounds almost, not
  exactly, the same. On a quota error switch whole speakers, never half a speaker.
- Never swap a speaker's finished takes for another model's without an A/B the user has heard.

Per episode write `cast.json` (speaker → description, gender, age, voice suggestion, post-FX notes: the
script's intent) and `cast_voices.json` (speaker → actual voice + base style: what the tools read).

## 5. Batching, and what it does to the takes

Why batch: quota counts requests, not seconds. `batch_tts.py` sends several lines of **one speaker** per
request ("Read each paragraph as a separate line with its own delivery … Leave a clear silence of about two
seconds between paragraphs"), then splits the take back into `<id>.wav`.

- **Size.** 12 lines (~100 s of audio) per request was reliable on the full Flash TTS model: ~110 lines in
  about 10 requests. Older models failed long batches ("audio stream could not be completed"; the tool halves
  the batch and retries, but every failed try costs quota) and one silently skipped lines.
- **Splitting.** Silence detection alone fails because dramatic pauses inside a line are as long as the gaps
  between lines. The tool asks the LLM listener for each line's start and end, snaps each cut to the nearest
  real silence, and deletes lines marked absent or too short (< 0.035 s per character) so the next run
  remakes them. Each batch therefore costs 1 TTS + 1 listen request.
- **Re-runs fill gaps.** Existing `<id>.wav` are skipped; an existing raw take in `_batch/` is re-split
  rather than regenerated. Run it 2–3 times.
- **One-word and very short lines** merge with neighbours or get cut inside batches. Generate them one per
  request with `tts.py` (or `regen_lines.py`).

What goes wrong in batched takes (all seen, on every model):

1. **Edge words move**: a line's first or last word lands in the neighbouring line's file.
2. **Dropped words**: the Lite model dropped whole words outright (e.g. «কুয়াশা», «পৌষের», «পাঁচ নম্বর»).
3. **Repeated phrases**: a sentence said twice inside one take.
4. **Invented tails**: made-up sentences after the last line of a batch (once an 85-second garbled tail after
   the closing line; once ten invented words after a line).
5. **Lumped lines**: two lines in one file, the next file "missing".

None of these is caught by listening to the whole track, by duration-per-character outliers, or by an LLM
asked to "compare against the script". That is what the gate is for.

## 6. Quota arithmetic

Per ~10-minute episode (95–110 lines, 6–7 speakers) the brief allowed **12 requests for the batch pass and 20
in total including fixes**. Actual totals: 12 (ep02, including 3 audition requests), 10 (ep04), 14 (ep06),
19 (ep07), 18 (ep08). So:

- plan `ceil(lines_of_speaker / 12)` per speaker, +1 per one-word line, then × ~1.7 for fixes
  (`lines_check.py` prints the first part);
- at ~25 requests per model per day that is **one episode per model per day**, with little left for
  auditions; do auditions on another model or another day;
- two episodes in parallel: put each on a **different model** (or a different day's budget) from the start;
- prefer the full model for narration; use the lighter model as the quota fallback, not the default.

## 7. The word gate (mandatory, before the first render)

```
python scripts/dg_check.py <voice_dir> [--ids a,b] [--workers 8] [--min-sim 0.6] [--language bn]
```

- Transcribes **each line's WAV separately** with Deepgram (`nova-3`; 8 in parallel, about a minute per
  episode) and diffs the words in code against the script with a fuzzy word match. Writes `dgcheck.json`,
  prints only flagged lines, ends with `FLAGGED id,id`.
- **Why Deepgram and not the LLM listener:** it is literal. An LLM listener fills in the words it expects
  ("chunked 'compare against the script' checks returned ALL OK on tracks where words were missing").
  Deepgram caught every word drop the user had heard. **Never accept an LLM "listen" verdict as proof that
  the words are right.**
- It flags: `missing` script words, two or more `extra` words, `repeat` (an n-gram heard more often than the
  script has it, or more than 1.25× the script's word count), and `ERR`.
- `heard: ERR` is a failed request under parallel load, not a bad take: rerun those ids with `--workers 2`.
- `edge_cut` in the JSON marks a missing first or last word, the classic split error.

**Read the flagged list; do not obey it blindly.** STT has its own spelling. Real problems are: a missing
first or last word, words that moved to the neighbouring line, a duplicated sentence, an invented tail.
Language-specific false positives are in section 9.

**Fix one line per request:**

```
python scripts/regen_lines.py <voice_dir> --ids a,b,c --model <full model> --alt <fallback model> [--tries 2]
```

It adds "Say every word of the text clearly, including the first and last word" to the style, re-checks each
try with Deepgram, keeps the take with the fewest missing words, and saves the old take in `_old/`. It scores
only missing words, so afterwards run `dg_check.py --ids a,b,c` again to see extras and repeats. Repeat until
only false positives remain. Log what you did (`TTS_LOG.md`: requests used per step, which flags you accepted
and why).

**Do not re-cut batch takes from LLM timestamps.** LLM timestamps on concatenated multi-line audio drift, so
every line after the first error is misaligned. Regenerate the line instead. Two things are acceptable when
quota is nearly gone, and each resulting line must pass `dg_check` on its own: trimming an invented tail or a
doubled sentence off an otherwise correct take with ffmpeg (keep the original), and moving a cut inside the
*raw batch take* using Deepgram's word times (not an LLM's). The user's standing preference was regeneration.

**Never regenerate a good line.** Keep existing takes; generate only what is missing or wrong; move superseded
takes aside (`_old/`, `takes_<model>/`), never delete them.

## 8. Verify the finished film

```
python scripts/verify_episode.py <episode_dir> <final.mp4> <voice_dir> [--language bn]
```

Cuts every cue's span out of the **delivered file** (times from the episode's own timeline), transcribes it and
diffs it against the script. It answers a different question from section 7: did every line survive the edit
and the mix? It catches a line cut short by a shot change, a mis-timed cue, a sound effect on top of a word.

- Expect more false positives than on clean takes (music and effects under the voice). Compare each flag with
  the clean take's result: "the clean voice files had already passed those same words" settles it.
- A flag that is new in the mix is usually a real masking problem: a conch started on the word that names it;
  a thump landing on a plosive turned পা into বা. Move the effect after the line or duck it under the word,
  then check again. Fix the mix, not the take.
- If the audio and its subtitle disagree in time, the subtitle "vanishes" while the line is still heard. Each
  subtitle must cover its whole line (the kit shows it from the line's start to just after its end).
- When a human reports a timestamp: map it to a line id with the timeline, regenerate **every** reported line
  even if the checker passed it (a fuzzy match can hide a wrong word that sounds wrong), re-render, then cut
  that span from the new file and transcribe it before saying it is fixed.

## 9. Language notes

**Bengali** (what the tables in `dg_check.py` already handle, and what they do not):

- Handled in code: digits for number words (১৯৯৭ for «উনিশশো সাতানব্বই»: when the transcript has digits, a
  missing number word is not counted), কী/কি, nukta and য়/ড়/ঢ়/ৎ folding, spaced or fused compounds through
  the fuzzy match and substring test (বড়মামি / বড় মামি, এল / এলো).
- Still flagged, usually falsely: names and rare words (লখু→লোকু, আগল→আগুন, মুখ ধো→মুগ্ধ), nasals (শাঁখ→শাক),
  near-homophones (বাড়ি / ভারী, ছাপ / ঝাঁপ, দপ / ধপ), words said quickly that fuse (এক-দুই-তিন), whispered
  or breathy ghost lines (আয়→হায়), and onomatopoeia.
- Real and common: first word of the first line of a batch clipped; one-word number lines missing or merged.
- Write years and counts in words in the script («উনিশশো ছিয়ানব্বই»), never digits.

**Another language** [general, untested]: pass `--language <code>` (it goes to Deepgram and selects the
tables), then extend `NUMBER_WORDS`, `EQUIVALENT` and `FOLD` in `dg_check.py` as false positives show up.
Lines are read from `text`, else `text_<code>`. The diff is word-based, so languages written without spaces
(Japanese, Chinese, Thai) need a tokenizer or a character-level comparison added first. Check that your STT
model supports the language well enough to be the literal reference; if it does not, the gate is only as good
as a careful per-line listen.

## 10. Mixing targets and per-speaker FX

Targets for the delivered file (measure on the **encoded** file: `scripts/deliver_check.sh`):

- **−16 LUFS integrated, true peak ≤ −1.5 dBTP.** Measured finals: −16.1 to −16.2 LUFS, −1.5 to −2.4 dBTP.
- Master the WAV to about **−2.0 dBTP**: AAC at 192 kb/s adds about 0.6 dB of overshoot on normal material.
- **A strong sibilant can overshoot by about 7 dB**: one narration word took a −2.1 dBTP master to +3.9 dBTP
  after encoding. The fix was to cut that frequency in the one take (original kept) and re-mux; the picture
  was not re-rendered. A check on the WAV alone would have passed.
- Speech on top: ambience and music ducked about 10 dB under speech, effects about 3 dB.
- Level each line by the loudness of its active speech, not its peak, so shouts, whispers and lines cut from
  one take sit level; give unvoiced whispers a few dB more. Trim takes with short fades so nothing clicks.
- Narrators: dry and close, no lip-sync. Characters: placed in the room or outdoors and panned a little by
  screen position.

**Voice FX are applied in the mix only; source takes stay clean** (so they can be re-checked, re-mixed and
reused). FX families we used: `ghost` / `hollow` / `hollow_soft` (quiet, close, slightly hollow: "never
roaring"), `memory` (a replayed line with reverb), `muffled` / `next_room` (through a wall), `phone`, `radio`,
`radio_far`, a far `field_call`, and creature voices built by chaining (a nasal band-pass with a wet slap and a
slight pitch-down double; a dry, papery, slowed whisper).

- Every FX costs intelligibility. A ghost line was still rated 2 out of 5 for clarity after +3 dB and shipped
  at +5 dB with no check left to confirm it; a deliberately muffled line was misheard even after +2 dB.
  Subtitle every FX line, keep a per-line gain table for trims, and prefer a lighter FX over a louder one.
- Replay a take instead of generating it twice: the cold open can reuse the elder's rule from a later scene
  under a second id with the `memory` FX (0 requests, and it is literally the remembered voice).
- Sound effects must not start on the word that names them; stings land after the word.
- Quiet detail sits lower than it meters; a hit that is all sub-bass is silent on phone speakers; steady low
  sine tones read as mains hum; tonal, pitched impacts read as a synthetic kick drum (keep impacts noise-based
  and short). These came from auditioning synthesised sounds one by one.

**The listener (`listen.py`)** is for mix character: clarity over music, masking, clicks, harsh effects, a
line that is too quiet. Budget about 6 checks on the final mix, on 16 kHz mono chunks of at most ~3 minutes.
Do not include the intended text in the question when judging accuracy. It contradicts itself (it called the
same clean hit "clean" once and "clipped" another time) and mislabels similar voices; confirm what it says
with numbers. Unless a person has listened, say so in the report.

## 11. Browser route notes (as the page was)

- Flow: create new dialog → the "Speaker 1 – <voice>" chip → search box `input[aria-label="Search voices"]` →
  click the button whose aria-label is the voice name → close panel.
- Style: newer models show a `Style` button opening a free-text box; older ones a `Scene` textarea instead.
- Text goes into `textarea[aria-label="Speech block text"]` with `Input.insertText`; press Run; the audio
  arrives as a `data:audio/wav` source on an `<audio>` element (24 kHz mono). Autoplay is muted by an
  injected listener.
- Switching model needs real mouse events (`Input.dispatchMouseEvent`); a JS `.click()` does not open the
  model picker.
- A quota hit shows a "quota" message plus an upgrade dialog that blocks clicks; the driver dismisses it and
  raises `QuotaError`.
- When the page changes, inspect it with `cdp.py eval '<js>'` and `cdp.py shot out.png` and update the
  selectors in `ais_tts.py`.
