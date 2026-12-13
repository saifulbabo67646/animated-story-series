<!-- Per-episode agent brief, generalised from the brief that produced episodes 3–8 of the source series.
     Fill every {PLACEHOLDER}, delete the comments and the optional blocks you do not need, save it as
     episodes/ep{NN}-{SLUG}/PROMPT.md and launch it under scripts/claude_guard.py (see SKILL.md step 9).

     Placeholders
       {N} {NN}            episode number, plain and zero-padded          {TITLE} {SLUG}   working title, folder slug
       {SERIES}            one-line description of the series             {ROOT}           absolute series root
       {STYLE}             the look in one line                           {LANG} {LANG_NAME} language code and name
       {SUB_LANGS}         subtitle languages, e.g. "bn + en"             {W}x{H} {FPS}    frame size and rate
       {RUNTIME}           target runtime range                           {WORDS} {LINES}  word and line targets
       {MODEL} {ALT_MODEL} TTS model and fallback                         {VOICE_ROUTE}    proxy | api | browser
       {TTS_BUDGET} {TTS_TOTAL}  requests for the first pass / including fixes   {LISTEN_BUDGET}  listen checks
       {MODEL_EP} {OTHER}  model episode to copy; the episode running in parallel (or delete that paragraph)
       {SKILL}             path of this skill folder                      {KIT}            toolkit folder name (house)
     Source values, for reference: 9:30–10:30 → 820–880 Bengali words, ~95–105 lines; --per 12;
     budget ≤ 12 requests, ≤ 20 with fixes; ≤ 6 listen checks; 1280x720, 24 fps. -->

Make episode {N} of {SERIES}, «{TITLE}», end to end: script → voices → {W}x{H} film. Same quality bar and
pipeline as episode {MODEL_EP}, which the user approved. Do not ask questions; decide yourself.

<!-- optional: parallel run -->
IMPORTANT: another agent is making episode {OTHER} in parallel right now, sharing the toolkit, the voice
quota, the CPU and about {RAM} GB of free RAM. Follow the "Parallel rules" below exactly.

---

Read first (all paths under `{ROOT}/`)
- The skill `{SKILL}/SKILL.md` and, before the matching phase, `references/character-consistency.md`,
  `references/voice-pipeline.md`, `references/toolkit-architecture.md`.
- Story bible `stories/BIBLE.md`: "Story {N}: {TITLE}" (logline, rule, cast, locations, beats, twist,
  thumbnail) plus Tone and House rules.
- Episode {MODEL_EP} as the model to follow: `stories/ep{MODEL_EP}/` (SCRIPT.md, voice/lines.json, cast.json,
  cast_voices.json) and `episodes/ep{MODEL_EP}-*/` (episode.py, sc*.py, cast.py, common.py, peek.py,
  sheets.py, thumb.py, youtube.md). Its final report is the last long `result` event in its `run.jsonl`.
- Toolkit `{KIT}/README.md` (including every "Added for episode …" section). Python env `{KIT}/.venv`.
- Fixed channel voices: `research/CHANNEL_VOICES.md`. Use them; pick new voices only for roles not covered,
  and record new recurring picks there.
- Look: {STYLE}. Language: {LANG_NAME} speech, subtitles {SUB_LANGS}.

Phase A: script (`stories/ep{NN}/`)
`SCRIPT.md`, `voice/lines.json`, `voice/cast.json`, `voice/cast_voices.json` in the formats of episode
{MODEL_EP} (`{SKILL}/templates/lines.schema.json`). Final runtime target {RUNTIME} → about {WORDS} spoken
words, about {LINES} lines, ≤ 25 words per line, modest pauses (0.3–0.8 s; longer only for the few beats that
need it). Numbers and years written as words; `…` for a held pause. Follow the bible beats, staged so the
toolkit can show them, and say in SCRIPT.md what you changed from the bible and why. Keep to the bible's
limits ({AGE_RATING}; {RESPECT_RULES}). Check with
`python3 {SKILL}/scripts/lines_check.py stories/ep{NN}/voice/lines.json --cast stories/ep{NN}/voice/cast_voices.json --language {LANG}`.

Phase B: voices (route: {VOICE_ROUTE}; keys come from the environment or `$ENV_FILE`, never from this brief)
`python3 {SKILL}/scripts/batch_tts.py --lines stories/ep{NN}/voice/lines.json --cast stories/ep{NN}/voice/cast_voices.json --outdir stories/ep{NN}/voice --model {MODEL} --per 12 --language {LANG}`
(rerun up to 2× to fill gaps). Single or very short lines individually:
`TTS_MODEL={MODEL} python3 {SKILL}/scripts/tts.py --voice V --style "..." --text "..." --out x.wav`.
Budget ≤ {TTS_BUDGET} TTS requests. On a quota error, switch the REMAINING speakers (whole speakers, never
half a speaker) to `{ALT_MODEL}` and continue. Never regenerate a good line.
- MANDATORY word check: `python3 {SKILL}/scripts/dg_check.py stories/ep{NN}/voice --language {LANG}`
  (Deepgram, literal transcription; flags missing, extra and repeated words). Batched takes silently drop
  words and shift them between neighbouring lines, and a listening model does not catch it. Remake every REAL
  problem one line per request:
  `python3 {SKILL}/scripts/regen_lines.py stories/ep{NN}/voice --ids a,b,c --model {MODEL} --alt {ALT_MODEL} --language {LANG}`
  (keeps old takes, re-verifies). Ignore the recogniser's own misspellings: digits for number words, spelling
  variants, names, rare words. Re-run dg_check until only such false positives remain. One-word lines,
  numbers and the first line of each batch are the most error-prone: check them with extra care.
  Total TTS budget including fixes ≤ {TTS_TOTAL}. Write `stories/ep{NN}/TTS_LOG.md` (requests, model, fixes).

Phase C: film (`episodes/ep{NN}-{SLUG}/`)
Build like episode {MODEL_EP} (reuse its code patterns). Cast specs in `cast.py`; a lineup sheet of this
episode's cast that you look at before staging (`references/character-consistency.md` §7). Deliverables:
`ep{NN}_{SLUG}_{H}p.mp4` ({W}x{H}, {FPS} fps, H.264 CRF 20, AAC 192k, −16 LUFS, true peak ≤ −1.5 dBTP on the
encoded file), `thumbnail.png` (the bible's idea), `youtube.md` (`{SKILL}/templates/youtube.md`: title,
description with chapters from the real timeline, tags, AI-voice disclosure).
- Preview render + per-scene contact sheets you look at before polish; ≤ {LISTEN_BUDGET} `listen.py` checks
  on the final mix (for balance and clarity, not for word accuracy).
- `{SKILL}/scripts/deliver_check.sh <final.mp4>`: ffprobe, ebur128, blackdetect, final contact sheet, small
  preview copy. Look at the sheet.
- FINAL MANDATORY CHECK:
  `python3 {SKILL}/scripts/verify_episode.py episodes/ep{NN}-{SLUG} episodes/ep{NN}-{SLUG}/ep{NN}_{SLUG}_{H}p.mp4 stories/ep{NN}/voice --language {LANG}`
  cuts every line out of the finished video and word-checks it; fix any real missing, extra or repeated word
  (regen the line → re-render or re-mix) before reporting.
- Every subtitle stays on screen for the whole time its line is spoken.
- Faces of the speaking characters are visible in every shot that has dialogue, including night shots.
- {EPISODE-SPECIFIC NOTES: lessons from the previous episodes' weak spots; anything this story needs that the
  toolkit does not have yet; cultural details to get right.}

<!-- optional: parallel run -->
Parallel rules
1. Rendering: wrap EVERY preview or final render and every heavy batch frame job in
   `flock {ROOT}/.render.lock <command>` so only one episode renders at a time; at most 3 workers inside.
   Single-frame peeks and contact sheets do not need the lock.
2. Toolkit edits: `{KIT}/` is a git repo. Put new reusable things in NEW modules (for example
   `{KIT}/ep{NN}_kit.py`, registered through the existing registries), not in rewrites of shared code. When
   you must edit an existing shared file, do it under `flock {ROOT}/.house.lock`, re-read the file right
   before editing, keep the change small and backward-compatible, then commit inside the same lock
   (`git -C {KIT} add <your files> && git -C {KIT} -c user.name=ep{NN} -c user.email=ep{NN}@local commit -m "ep{NN}: <what>"`).
   Never revert or reformat the other agent's changes. If an import breaks, check `git -C {KIT} log` and
   `diff` before fixing.
3. Before your final render, make sure the earlier episodes still import (`python -c "import episode"` from
   their folders); do not render them.
4. Document additions in the README under "Added for episode {N}" (append-only, under the toolkit lock).

End with a short report: runtime, scene timestamps, voice cast (TTS requests used, model), word-check and
listen findings, toolkit additions, the output of the delivery checks, and honest weak spots.
