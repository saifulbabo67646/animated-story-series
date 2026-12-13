---
name: animated-story-series
description: Production pipeline for narrated or voiced animated story videos made in code, from a single short or one episode up to a whole series or channel. Use when asked to make a story-driven animated video, episode, Short or series with voices, subtitles and consistent characters, in any style or genre (horror, folk tale, comedy, kids, religious or history stories, explainer stories; flat vector, paper cut-out, ink, anime-ish, chibi, silhouette). Covers series bible, script and lines.json, character design and consistency (model sheets, turnarounds, expressions, poses, lip-sync), the reusable animation toolkit, TTS voices with a word-accuracy gate, rendering, delivery checks, YouTube packaging and running one agent per episode.
---

# Animated story series

This is the production line that made an eight-episode animated series: 2D cartoons of about ten minutes,
each with 5–7 synthetic voices, two-language subtitles, original sound, a thumbnail and a YouTube package,
each built end to end by one headless agent in a few hours. The stories were Bengali village ghost stories.
The pipeline does not care: it works for any story told by a narrator and characters, in any look.

Three things carry the quality, and each has a gate you cannot skip:

1. **Characters are data.** One spec per character, drawn by one function, checked on sheets. That is why
   a face is the same in shot 3 and in episode 7. → `references/character-consistency.md`
2. **Every spoken word is verified by a literal speech-to-text diff**, on the takes and again on the
   finished film. Synthetic voices drop and move words, and listening models do not notice.
   → `references/voice-pipeline.md`
3. **You look at what you made before you spend a render on it**: stills, sheets, preview, then final.

**With make-the-film.** `make-the-film` is how to work on one film from an open brief: find what happens,
proof the biggest doubt, get to a workprint, look, name, change, deliver what you saw. This skill is the
production around that for voiced story episodes: the bible, the script contract, voices, the shared
toolkit, the gates, the packaging, and many episodes by many agents. Use both. Inside step 6, work the
make-the-film way: the preview render is the workprint and the contact sheets are the looking. One
difference: a series builds its toolkit up front because every episode will share it, but new pieces still
come out of the episode that needs them.

Marks used in the references: **[house]** or **[series]** = from the production's code and measured runs;
**[craft]** / **[general]** = recommendation that was not measured there. Numbers in this file are from the
production unless marked.

## Files

| Read | When |
|---|---|
| `references/character-consistency.md` | before designing a cast or a rig, and before reviewing an episode |
| `references/voice-pipeline.md` | before casting or generating any voice |
| `references/toolkit-architecture.md` | before building or extending the toolkit, and before the first render |
| `references/series-and-channel.md` | for a series, a channel, a reference study, or sensitive material |
| `templates/` | `series_bible.md`, `episode_brief.md`, `lines.schema.json` + `lines.example.json`, `cast_voices.example.json`, `character_spec.example.py`, `youtube.md` |
| `scripts/` (`scripts/README.md`) | voices: `tts.py`, `batch_tts.py`, `regen_lines.py`, `ais_tts.py`, `cdp.py`; checks: `lines_check.py`, `dg_check.py`, `verify_episode.py`, `deliver_check.sh`, `listen.py`; agents: `claude_guard.py` |

The series this came from lives at `~/work/channel/bhuter-golpo/` on the authoring machine (not part of this
repository)
(`house/` is the toolkit, `house/README.md` its API, `stories/` the bible and scripts, `episodes/` the
episode code). When it is there, read it as the worked example and reuse the toolkit; this skill does not
depend on it.

## Quick start

**A one-minute test episode first.** It exercises every stage once and costs one voice request per speaker
plus fixes.

1. Turn the idea into one cold open: 6–12 lines, 100–150 words, a narrator and one or two characters,
   ending on a hook line. Write `voice/lines.json` and `voice/cast_voices.json` from the templates; run
   `lines_check.py`.
2. Design those characters as specs (`templates/character_spec.example.py`), draw a lineup sheet and a
   turnaround of the lead, and look at them.
3. Stage it as 4–8 shots with placeholder timing, in the existing toolkit or a minimal new one.
4. Generate the voices (one request per speaker), run `dg_check.py`, fix flagged lines with `regen_lines.py`.
5. Preview render → contact sheet → fix → final render → `deliver_check.sh` → `verify_episode.py`.

**Then a full episode:** steps 2–8 below for one story. **Then a series:** the bible for all stories
(step 2), the toolkit demo and episode 1 approved by the user, then one agent per episode (step 9).

**Another style, for example "ink-wash Japanese folk tale, English narration, vertical 9:16 Shorts":**

| Step | What changes |
|---|---|
| 0 Brief | 9:16 frame (the operator's Shorts default was 540×960, 30 fps, 60–120 s); English speech; subtitles English only or English + Japanese |
| 1 Reference | study Shorts instead of long videos; hook inside the first 2 s |
| 2 Bible | a traditional tale is free to adapt, a modern author's retelling is not; state the source; one structural device per Short |
| 3 Script | `text_en` is the spoken field; measure the narrator's words per minute before fixing word counts ([general] 130–150 for unhurried English) |
| 4 Toolkit | keep the pipeline, replace the drawing: wash fills, brush outlines, 12 fps motion inside the file, tall sets, subtitles in the lower-middle third clear of the Shorts interface |
| 5 Voices | same tools with `--language en`; the word gate works for any language written with spaces |
| 6–8 | same gates; the title formula and thumbnail come from studying that genre's top videos |

## 0. Brief and decisions

Settle these before writing anything, in one message to the user. If nobody answers, write down the
defaults you chose and go on.

**Ask the user** (only they know): the language and dialect of speech and of subtitles; the audience and age
limit; cultural or religious limits and who reviews them; a reference channel, if any; the voice route and
budget (free quota, a paid key, or their own recordings); where they want review gates; the schedule.

**Decide yourself**: the look within what they described; frame and codec (the production default was
1280×720, 24 fps, H.264 CRF 20, AAC 192 kb/s; subtitles burned in); runtime and word count; the cast's
voices, by audition; the toolkit design; everything in the script.

**Compute**: 2D on CPU is enough. Plan about 2 minutes of render per minute of 720p video on 3 workers and
about 2.8 GB of memory at peak; measure both on a short test before the first long render. A GPU pays only
for 3D, volumetric or shader-heavy looks (see the `colab-gpu` skill).

**Review gates that worked**: the user approves (1) the bible, (2) the toolkit demo reel and cast lineup,
(3) episode 1. After that, episodes run unattended and the user reviews finished films.

Done when the choices are written where every later agent will read them (the top of the bible).

## 1. Reference study (optional)

When the user points at a channel: catalogue its videos by views, download the top five small, make contact
sheets, have the audio transcribed and broken down, and write `research/REFERENCE_ANALYSIS.md`: title
formula, structure with timings, voice count, pacing, look, description layout, and where you can do better.
Commands and the method are in `references/series-and-channel.md` §1.

**Take the formula, never the stories.** Hook patterns, structure, length, title and thumbnail style are
free; so are folklore and public-domain material. A channel's plots, characters, names, lines and catch-
phrases are not. List them in the bible under "What stays out", and give the series a signature of its own.

Done when the analysis names what performs and why, and the "stays out" list exists.

## 2. Series bible

One document every episode agent reads (`templates/series_bible.md`): what the series is; tone (picture,
sound, feeling); house rules (story structure, limits, craft numbers); recurring elements; release order;
then each story with its title, logline, rule or premise, cast with voices described in words, locations,
**beats with timestamps**, the twist, and a thumbnail idea.

- Write rules an agent can check: "cold open ≤ 45 s", "three or four beats, each checkable", "the child acts
  at the climax".
- Vary endings and leads across the season on purpose.
- An anthology's identity is its fixed elements: the same narrator voice, the look, the structure, one
  recurring object, the closing ritual.
- **Length arithmetic.** Bengali narration was planned at about 105 words per minute. Measured: 1018 words
  with long pauses ran 12:23; 820–880 words in 95–105 lines with 0.3–0.8 s pauses ran 9:30–10:30. For another
  language, generate one paragraph with the narrator voice, measure words per minute, and use that.

Done when every story has timed beats and a cast, and the user has approved it (if that gate was agreed).

## 3. Script and `lines.json`

Per episode: `SCRIPT.md` (title, logline, what changed from the bible and why, a runtime table, cast,
locations, then scenes with staging, hands and reactions, sound cues) and the voice contract:

```json
{"id": "s03_l07", "speaker": "grandmother", "style": "Old woman, slow, stern; the rule, each sentence separate.",
 "text_bn": "রাতের পথে মাছের নাম মুখে আনতে নেই।", "text_en": "Never name a fish on the road at night.", "pause_after": 0.6}
```

- **ids in play order**, unique and stable; they name the take files and the cues.
- **`speaker`** is a key of `cast_voices.json` (`speaker → {voice, style}`); **`style`** directs this one
  line in English and is never spoken.
- **Spoken text** in `text_<lang>` (or `text`); other `text_<lang>` fields are subtitle translations.
- **≤ 25 words per line**, because voices garble and cut long lines, and a subtitle must fit two lines.
- **Numbers and years as words**, because TTS reads digits unpredictably and the word gate cannot compare
  them. **`…` marks a held pause.** Nothing but speech in the text: a stage direction would be read aloud.
- **`pause_after`** in seconds: 0.3–0.8 normally, over 1 s only on the few beats that need it. Pauses add up
  (126 s in the 12-minute episode).
- Keep each speaker's line count near a multiple of the batch size, and replay a take instead of writing
  the same line twice: both save voice requests.

Run `python3 scripts/lines_check.py voice/lines.json --cast voice/cast_voices.json`. Add 35–40 s to its
runtime estimate for cards and silent holds (measured on two episodes).

Done when `lines_check.py` reports no errors and the estimate fits the target.

## 4. The toolkit ("house kit")

Build it once, as its own run, and let it grow with each episode. It is a package and a git repo beside the
episodes. A minimal kit needs: a **rig** driven by character specs, in any view; **poses and gesture clips**
with a planted-feet walk; **faces and visemes**; **set and prop registries**; **light and shadow** with
moods; a **camera**; **subtitles and cards**; **sound** (beds, effects, music, a ducking mixer, mastering);
an **episode/shot pipeline** where `say(line_id)` places voice, subtitle and lip-sync and falls back to an
estimated duration when the take does not exist yet; a **renderer with parallel chunks**; and a **preview
mode**. A frame must be a pure function of time, so chunks can render in parallel.

- The kit run ends with a **demo reel and a cast lineup** for the user. Fix weak spots in the library, not
  in the demo.
- **New reusable pieces go in new modules** (`ep05_kit.py`) that register by name, plus an append-only
  README section "Added for episode N". Shared files change only under the toolkit lock, in a small
  commit.
- **Smoke-test old episodes** (`python -c "import episode"` in their folders) before each final render.
- For another look, keep the pipeline and replace the drawing layers.

Architecture, API examples, performance numbers and the extension rules: `references/toolkit-architecture.md`.
Character rig, turnarounds, expressions, poses: `references/character-consistency.md`.

Done when the demo plays with sound, the lineup and turnaround sheets pass the reviewer checklist, and the
render speed and peak memory are written down.

## 5. Voices

1. **Route.** In order of preference: a Gemini-compatible proxy over playground accounts, the playground
   in a signed-in browser over CDP, a Google API key; or another provider that fills `voice/<id>.wav`.
   Observed free limits: about 25–30 TTS requests per model per day on the playground routes, about 10 on
   the free API. Failed requests count. Keys come from the environment or `$ENV_FILE`; never print or embed
   one.
2. **Cast.** Audition 2–4 voices per new role on that role's longest line. Fixed channel roles (narrators,
   elders) keep their voice for the whole series in a table (`research/CHANNEL_VOICES.md`). Start every
   style with age, voice and accent. One model per speaker per episode.
3. **Batch.** `batch_tts.py --model <full model> --per 12` sends 12 lines of one speaker per request and
   splits the take; rerun it up to twice to fill gaps. One-word lines go one per request (`tts.py`).
4. **Budget.** A ~100-line episode took 10–19 requests including fixes; the brief allowed 12 for the first
   pass and 20 in total. That is about one episode per model per day.
5. **Gate (mandatory, before the first render).** `dg_check.py <voice_dir>` transcribes every take with
   Deepgram and diffs the words in code. Remake each real problem one line per request with
   `regen_lines.py <voice_dir> --ids … --model … --alt …`, and repeat until only the recogniser's own
   misspellings remain (digits for number words, spelling variants, names, rare words).

Three rules: **never trust a listening model's verdict on word accuracy** (it hears the words it expects,
and passed tracks with words missing); **never re-cut batch takes from an LLM's timestamps** (they drift, so
every later line shifts; regenerate the line); **never regenerate a good line**.

Done when `dg_check.py` flags only false positives you have read one by one, and `TTS_LOG.md` says what was
spent and what was accepted.

## 6. Build the episode

- **The shot list is code**: one function per shot, grouped in scene modules, timed by the voice cues
  (`c = s.say('s03_l07')`, then stage against `c.t0`, `c.t1`). Build the picture before the voices exist;
  it re-fits when they arrive.
- **Cast first**: this episode's specs and named variants in `cast.py`, a lineup sheet, a test sheet of new
  props and sets. Look at them before staging.
- **Rhythm**: a shot change every 5–10 s (48–61 shots per episode). [craft] Wide to establish, closer for
  the line that matters, an insert for the clue, a slow push-in where tension builds.
- **Acting**: the speaker's face is visible and lit; listeners look and react a beat later; nobody stands in
  the default pose for a whole shot; hands do things. The beats per line are in
  `references/character-consistency.md` §4.
- **Per-scene contact sheets** as you go (a labelled strip of one scene without rendering video), then
  **preview → polish → final**: a 640×360 preview of the whole film costs about a third of a final and has
  found crashes a still never would. Re-check for late voice takes before the final.
- **One render at a time per machine**: `flock <root>/.render.lock <render command>`, at most 3 workers.
  Sound-only fixes are re-mixed and muxed onto the rendered picture; do not render the picture again.

Done when the preview has been watched as sheets scene by scene, every fix was looked at again, and the
final render exists.

## 7. Gates before delivery

Run all of them on the **delivered file**; a number measured anywhere else does not count.

| Gate | How | Pass |
|---|---|---|
| Container | `deliver_check.sh <final.mp4>` → `probe.txt` | codec, size, fps as briefed; video and audio the same length |
| Loudness | same → `loudness.txt` (ebur128 on the encoded file) | −16 LUFS (±1), true peak ≤ −1.5 dBTP |
| Black frames | same → `black.txt` | every stretch is a fade or a card you meant |
| Contact sheet | same → `sheet.jpg`, **opened and looked at** | reviewer checklist, `character-consistency.md` §7.3 |
| Every line | `verify_episode.py <episode_dir> <final.mp4> <voice_dir>` | no real missing, extra or repeated word; each flag compared with the clean take |
| Subtitles | on the sheets and the timeline | each subtitle is on screen for the whole time its line is heard; none stacked; none over a face or a clue |
| Faces | on the sheets | the speaker's face is visible in every dialogue shot, night shots included |
| Mix | ≤ 6 `listen.py` checks on chunks | no masking, clicks or buried effect lines (a critic, not proof) |

A failed gate means fix and re-run that gate, not explain it in the report.

Done when every row passes on the file you are about to hand over.

## 8. Delivery

- **Master** (`epNN_slug_720p.mp4`) and a **small preview copy** for chat (854 wide, CRF 30: 16–19 MB for
  ten minutes; `deliver_check.sh` makes it).
- **`thumbnail.png`**, staged with the kit from the episode's own cast: one face with a strong emotion, the
  countable anomaly, the threat as a silhouette, three to five words of text.
- **`youtube.md`** (`templates/youtube.md`): the title in the channel's formula (≤ 100 characters); a
  description with a hook paragraph, an English paragraph, **chapters taken from the render's timeline**,
  the fiction and **AI-voice disclosure**; tags; a pinned comment; upload settings (synthetic content: yes).
- **Shorts**: write every cold open so that it stands alone (≤ 45 s, ends on the hook line), then re-stage
  it vertically with the same takes. This was planned in the bible and not produced in the eight runs.
- **A report**: runtime, scene timestamps, voice cast and requests used, gate results, toolkit additions,
  and honest weak spots. The next episode's brief quotes those weak spots.

Done when the folder holds the master, the preview copy, the thumbnail, `youtube.md` and the sources.

## 9. Running it with agents

One headless agent per episode, script to film, from `templates/episode_brief.md`:

```bash
cd <root>/episodes/ep05-slug
python3 <skill>/scripts/claude_guard.py run.jsonl -- claude -p "$(cat PROMPT.md)" --model <model> \
  --allowedTools "Bash Read Write Edit Glob Grep Skill TodoWrite" --permission-mode acceptEdits \
  --max-turns 600 --output-format stream-json --verbose --add-dir <root> <skill> 2> run.err
```

- **The usage guard.** `claude_guard.py` writes the stream to `run.jsonl` and kills the job (exit 75) when
  a rate-limit event shows paid overage, a rejection, or utilisation ≥ 0.98. **Always pass `--model`**: the
  CLI's default can change and may point at a model whose included quota is already spent, and the run
  would then bill as overage.
- **Resuming.** `run.jsonl.guard` holds the reason, the reset time and the `session_id`. After the reset:
  `claude -p "continue" --resume <session_id>` under the guard again. Resume a killed run (exit 143 is
  usually the out-of-memory killer); do not start over.
- **Timing.** An episode took about 1.5–4 hours of agent time. The final report is the last long `result`
  event in `run.jsonl`.
- **Two episodes in parallel** share everything, so the brief states the rules:
  1. every render under `flock <root>/.render.lock`, because two renders do not fit in memory;
  2. toolkit: new modules, or shared files under `flock <root>/.house.lock` with an immediate commit of
     your own files only; never revert the other agent's work;
  3. voices: a different TTS model (or a different day's quota) per episode, switching whole speakers on a
     quota error;
  4. old episodes still import before your final render.
- **You still verify each delivery yourself**: probe, sheet, loudness, `verify_episode.py`. An agent's
  report is a claim.

Done when every episode has passed step 7 on your own check, not only in its agent's report.

## 10. Pitfalls we hit

**Voices**
- **Batched takes drop words and shift them into the neighbouring line**, on every model; the first word of
  a batch and one-word lines suffer most. Only the per-line word gate finds it.
- **The Lite model drops whole words.** Use the full model for narration; keep Lite as the quota fallback.
- **Repeated phrases and invented tails** (once 85 seconds of garble after the last line). Regenerate; trim
  with ffmpeg only when quota is gone, and re-check the line.
- **A subtitle vanishes while its words are still heard** when a take is mis-cut and its words sit in the
  next file. Fix the takes; do not stretch the subtitle.
- **Recogniser misspellings are not errors**: digits for number words, spelling variants, names, rare
  words. Read each flag; never remake a good line for one.
- **No boy voices**: male voices sound about thirty. Cast young female voices for boys and direct the age
  in the style.
- **Whisper styles and ghost effects cost clarity.** Write "hushed"; apply effects in the mix only; subtitle
  every effect line.

**Sound**
- **A sibilant overshoots after AAC**: one word took a −2.1 dBTP master to +3.9 dBTP in the encoded file.
  Master to −2.0 dBTP, measure the encoded file, tame the one take.
- **An effect that starts on the word that names it masks the word.** Stings land after the word.
- **Sub-bass hits vanish on phones and steady low tones read as mains hum.** Audition effects one by one.

**Picture**
- **Over-bright ghosts**: a self-lit figure glowed white. Dim its own light (0.55) and pull it toward grey.
- **Flat cut-out ghosts**: a single flat shape reads as cardboard and goes faint on dark sets. Check it at
  the size and darkness of every shot; give it motion, cloth and a lighter ground behind it.
- **Night shots too dark**: wide night shots lost the faces. Keep lamp and moon pools bright over a dark
  toe and add a little fill on faces.
- **Lantern wash-out**: a lamp near a face burned it out. Roll highlights off softly instead of clipping.
- **Numerals overlapping**: count numerals crossed and overlapped when gathered into a row. Lay rows out
  in code (the kit's `slide_row`), and move the subtitle to the top when the clue is low in frame.
- **Stiff sits**: seated figures sat bolt upright. Drop the pelvis, lean, shrug, and keep idle sway on.
- **A raised arm or a held prop hides the mouth; a 3/4 smile can read as an eerie grin.** Check close-ups
  in the view you use.
- **Complex-script text needs a shaping engine**; check it and the fonts before drawing any subtitle.

**Process**
- **Models defaulting to a paid tier**: a run that names no model can land on one whose included quota is
  spent and bill as overage. Name the model; use the guard.
- **Two renders at once, or more than 3 workers, run out of memory.** Lock, and measure first.
- **`mv … && flock … render` strands files** when the queue is killed. Do the move inside the lock.
- **Crashes found only in a full preview** (a lip-sync read past the end of a clip; two actors targeting
  each other, which killed a 22-minute final). Preview the whole film before every final.
- **Chapters from the script are wrong.** Take them from the render's timeline.
- **Trusting a report.** Open the sheet and run the gates yourself.
