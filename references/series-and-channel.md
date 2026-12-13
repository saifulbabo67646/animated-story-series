# Series and channel: reference study, bible, titles, thumbnails, Shorts, schedule, respect rules

What makes eight films a series, and a series a channel. Facts marked [series] come from the season that
produced this skill (eight Bengali horror cartoons of 9:30–12:23); [notes] from the operator's notes on
running story channels; [general] are recommendations that were not tested there.

## 1. Studying a reference channel (optional)

Do this when the user says "like this channel". The goal is the **formula and the look, never the stories**.

1. **Catalogue and sort by views** [notes]:
   `yt-dlp --flat-playlist --print "%(view_count)s|%(duration)s|%(title)s" <channel_url>/videos` (and
   `/shorts`; Shorts views may print NA). The spread shows which hook works; the weakest videos show what to
   avoid.
2. **Download the top ~5 at 360p with metadata**:
   `yt-dlp -q -f "bv*[height<=360]+ba/b[height<=360]" --merge-output-format mp4 --write-info-json -o "%(id)s.%(ext)s" <url>`.
   A single 403 is common; skip that video. The info JSON holds tags, the full description and `chapters`,
   which give the beat structure for free. Subtitle downloads often hit 429 and abort the run; fetch them
   separately if needed.
3. **Contact sheets** (`fps=1/15,scale=256:-1,tile=8x5`) that you look at: busts or full bodies, are hands
   shown, shot rate, cards, end card, palette, subtitles.
4. **Audio breakdown**: extract mono 32 kb/s MP3 and ask a listening model (`scripts/listen.py`) for a
   transcript with speaker labels, the distinct voices (gender, age, role), the narration-to-dialogue ratio,
   music and effects, words per minute, beats with timestamps and the outro. Each call takes 2–4 minutes; run
   them one at a time. Use it for structure, not for exact words.
5. **Write `research/REFERENCE_ANALYSIS.md`**: views table, title formula, setting, structure with timings,
   voice count and source, sound, picture, description layout, and a section "where we can beat it". Every
   later brief points at this file.

When only one video is given and `yt-dlp` is blocked [notes]: the oembed endpoint gives the title, the
thumbnail URL gives the palette and design, and frames can be grabbed from the player in a browser (check the
grabs differ before trusting them; identical files mean an ad). Tile them into a style sheet and brief the
style in words too, with "match its style, not its content".

What the study of one channel produced [series]: a title formula (nostalgic setting + a count that comes out
one too many + one emoji + fixed suffix), a 9-minute structure (cold open to 0:45, title card, daytime setup,
three or four escalating beats, an elder's backstory, climax, a present-day epilogue, an in-world call to
action), 5–7 voices, about 95–115 words per minute with long pauses, flat 2D bust-up characters at 640×360
with no burned-in subtitles, and the list of where to do better: full-body rigs with hands, lip-sync and
reactions; two-language subtitles; higher resolution; entirely original stories.

### The originality line

**Free to use:** the format: hook patterns, setting and era, structure, title and thumbnail style, length,
voice count; and folklore or public-domain material (traditional creatures, classic tales, scripture stories,
history), even when the reference used the same creature.

**Not yours:** that channel's specific plots, characters, names, wordings of rules, lines, recurring props-as-
hooks, narrator catchphrases, call-to-action wording, art assets and music.

How to hold the line [series]:

- List the reference's plots and names in the bible under **"What stays out"**, so every later agent sees
  what not to drift into. Ours listed each of their hooks and ten character names.
- Where a public-domain creature or a hook pattern is shared, make "the object, the rule, the scenes and the
  ending … different by design".
- Find a **signature of your own**. Ours: the elder's rule is true but incomplete, and the child completes it
  ("This is what separates us from the reference, where the elder is simply right").
- A modern author's original story is not folklore just because it feels old. Check the source and its
  copyright term before adapting [general].
- When the user asks to copy winning plots for reach, explain the risk (reused-content demonetisation,
  copyright claims, "copy channel" comments) and offer this line instead [notes].

## 2. The series bible

One document, written before any episode, that every episode agent reads. Template:
`templates/series_bible.md`. Ours (`stories/BIBLE.md`, 470 lines for eight stories) has:

1. **One paragraph: what the series is** (setting, the formula in one sentence, what is original).
2. **Channel name ideas** with a reason each, and the note that availability was not checked.
3. **Tone** in three paragraphs: Picture (style, palettes, light logic, how the antagonist is shown, on-screen
   text, shot rate, subtitles), Sound (beds, motifs, silence rules, how special voices sound, the narrator's
   manner), Feeling (the order of emotions and who can watch it).
4. **House rules**: Story (the structural rules every episode follows), Limits (age rating, what is never
   shown, respect rules, the originality line), Craft numbers (words, lines, voices, locations, language
   register, title length, Shorts, pinned comment).
5. **Release order** table: working title, hook in the title, keyword, lead, type of ending, slot; with the
   strongest hooks first and seasonal stories on their dates.
6. **Each story**: YouTube title, logline in both languages, the rule or premise in the source language with
   a translation, cast table (name, age, role, voice described in words), locations, **beat outline with
   timestamps**, the twist in one paragraph, the thumbnail idea with its text.
7. **What stays out.**

Rules that made the bible useful [series]:

- **Structural rules are specific and checkable**: "Cold open ≤ 45 s", "Three or four scare beats, each
  checkable: something a child could count, measure or touch the next morning", "The child acts at the
  climax", a recurring object "lit by a visible hand". An agent can verify its script against them.
- **Vary the endings on purpose** across the season (ours: compassionate 5, clever-child 2, chilling 1) and
  the leads (boy/girl, different households), so episodes do not feel stamped.
- **Describe voices as character, not as voice names**: "hoarse, slow, stern, then trembling and girlish".
  Casting to actual voices happens later (`voice-pipeline.md`).
- **The episode script may change the bible outline**, and says so in a section "What changed from the bible
  outline (and why)": to fit the voice budget, to stage what the toolkit does well, to explain a clue.
- **An anthology gets its identity from fixed elements, not from a recurring cast** [series]: the same
  narrator and elder voices in every episode, the house look, the story structure, one recurring object, the
  present-day coda and the in-world call to action. A series with a recurring cast adds the frozen character
  specs (`character-consistency.md`).

### Length arithmetic

| Measured [series] | Words | Lines | Pauses | Runtime |
|---|---|---|---|---|
| Episode 1 | 1018 | 111 | long (126 s in total) | 12:23 |
| Episode 2 | 854 | 92 | 46 s in total (0.2–0.9 s; 1.0–1.4 s on five dread beats) | 9:34 |
| Episodes 4, 6, 7, 8 | within the 820–880 target (ep08: 97 lines) | | modest | 9:35, 9:38, 9:37, 10:16 |

- The planning figure was **about 105 spoken Bengali words per minute** including normal pauses; the bible's
  first target (950–1030 words) overshot nine minutes by three, so the working target became **820–880 words,
  about 95–105 lines, pauses 0.3–0.8 s** for 9:30–10:30.
- `scripts/lines_check.py` computes words ÷ wpm + pauses. On episodes 1 and 2 that estimate was 35–40 s
  shorter than the finished films, the difference being cards, fades and silent holds. Add that.
- **Another language: measure, do not assume.** Generate one 150–200-word passage with the chosen narrator
  voice and style, divide words by minutes, and use that figure. [general] Unhurried English narration is
  usually planned at 130–150 wpm; languages written without spaces need a character-based rate. After the
  first episode, replace the estimate with the real ratio, as we did.
- Narration share was 50–60 % by the bible, 56 % measured in episode 2. More narration is cheaper to voice and
  easier to stage; more dialogue is livelier and needs more acting.

## 3. Titles

The formula that the reference's view counts supported, and that every episode used [series]:

```
<era + cosy setting>… <the anomaly, as a count, in words> <one emoji> | <genre keyword> | <romanised keyword>
৯০-এর দশকে সরস্বতী পুজোর রাতে স্কুলে… খাতা রাখলাম সাতটা, ভোরে আটটা 😨 | ভূতের গল্প | Bhuter Cartoon
```

- ≤ 100 characters including the suffix; one emoji; the hook stated in words in the title.
- The fixed suffix carries the search terms in both scripts and stays the same across the channel.
- In the reference, an English-only title and moral "lesson" stories were the weakest performers; the count
  anomaly was "the single strongest pattern".
- The working title (one or two words) goes on the title card, not on YouTube.

For another genre, derive the formula the same way: sort a successful channel's titles by views and write
down what the top ones share. [general] The parts that usually transfer are a concrete setting, one specific
anomaly or question, and a constant suffix.

## 4. Thumbnails

[series] Each bible story carries a thumbnail idea, and each episode makes `thumbnail.png` (1280×720) with a
small script (`thumb.py`): one or two extra shots are staged with the kit (`@ep.shot('s99_thumb', …)` and
`ep.still(...)`), then Pillow composes them and sets the text with the shaping engine, a thick dark stroke
and a soft glow behind it.

The pattern that every idea followed:

- **One face with a strong emotion**, lit by the thing it is looking at.
- **The anomaly as an object you can count** (seven bright notebooks and one glowing yellow one).
- **The threat as a silhouette or shadow** behind, not a monster face.
- **Three to five words of text** stating the count: «রাখলাম ৭ · ভোরে ৮».
- The channel's recurring palette, so thumbnails look like one shelf.

Build it from the kit, with the episode's own cast specs, so the thumbnail character is the film character.
Stage the face larger and brighter than any film frame would; a thumbnail is seen at about 10 % of its size.
Composing one is also a last look at the designs: one of our prop animations was found to be upside down
while its thumbnail was being staged.

## 5. Description, chapters, tags, disclosure

Template: `templates/youtube.md`. What each episode delivered [series]:

- **Description**: a hook paragraph in the audience's language that names the creature or topic and ends on a
  question; an English paragraph (what it is, the setting, the folklore term in both scripts, "Bengali audio
  with Bengali and English subtitles"); chapters; the disclosure block; an in-world closing line; ~10 hashtags.
- **Chapters come from the render's own timeline** (`python episode.py --timeline`), never from the script.
  The first is 0:00, the title card is folded into the first chapter, each chapter is longer than 10 s; episode
  8 had 12, each titled as a small hook.
- **Tags**: the genre term in native script and in two or three romanisations, the creature or topic the same
  way, the festival or season, the era, the episode's title.
- **Disclosure, always**: "This is a work of fiction. Character voices are AI-generated (text-to-speech).
  Animation, music and sound are original." And in the upload form, **Altered or synthetic content: Yes**.
- **Made for kids**: a channel-level decision for the user; for gentle horror the usual choice was "No".
- **Pinned comment**: a question that invites the viewer's own version of the story's theme.
- **End screen**: lay out the last 20 s for it (a subscribe element and a next-video or playlist element over
  drawn panels) and say where the elements go.
- **In-world call to action**: the subscribe line is spoken by a character, in the story's voice, followed
  by the episode's rule addressed to the viewer. It is written per channel; do not reuse a reference's wording.

## 6. Shorts

- [series, planned in the bible; no Short was cut in the eight runs, so treat this as a plan] "Each cold open
  is cut as a vertical Short (≤ 45 s) ending on the narrator's hook line, published a day before the
  episode." This is why the cold-open rule matters: a cold open that shows the scare, states the rule and
  ends on the title hook is already a complete Short.
- [notes] Shorts made as Shorts: vertical, 540×960 final by default, 30 fps, 60–120 s, the hook in the first
  2 s, subtitles in the lower-middle third clear of the Shorts interface (about the bottom 20 % and the right
  15 %), plus a thumbnail frame.
- [general] Do not crop a 16:9 render to 9:16. Re-stage the cold-open shots for the vertical frame with the
  same shot functions and a different camera (the kit's `framing()` of one or two characters), re-flow the
  subtitles, and render that as its own small episode with the same voice takes. End on a card that names the
  full episode.

## 7. Release schedule

- **Strongest hooks first** [series]: the release order leads with the purest examples of the formula, and
  variants come later.
- **Seasonal stories on their dates**: two episodes were written for festivals and slotted in those weeks
  ("check the year's date"); the season as a whole was a winter season released in winter.
- **Cadence follows production capacity**: with free-tier voices (about ten requests per episode, about two
  episodes of voices per day per model) and one render at a time, production was run two episodes at a
  time; the bible's release slots were roughly weekly. Publish slower than you can produce, so a rejected
  episode does not break the schedule [general].
- **A finale says so**: the last episode's end card and description announce the next season instead of a
  next episode, and its end screen uses a playlist element.
- **Review gates** [notes]: the user approves the toolkit demo and episode 1 before the rest are produced;
  nothing is published without the user's approval of the script (for religious content, ideally a scholar's).

## 8. Cultural and religious respect

Generic rules [general, in the spirit of the specific ones below]:

1. **Show a community's home, food, dress, speech and festivals as ordinary and with affection**, never as
   exotic or as the source of the horror or the joke.
2. **Nobody's belief is the punchline, and no faith defeats another.** Do not resolve a plot with a religious
   object or rite used as a weapon.
3. **Follow each tradition's own depiction rules** for the divine, prophets, saints and sacred objects; when
   unsure, show less: hands, feet, light, landscape, a covered form.
4. **Source sacred or historical material and say where it is from**; mark anything written from memory as
   "to verify" until checked; leave out or label doubtful material.
5. **Do not synthesise sacred recitation or chant**; show the text on screen in a properly shaped font.
6. **Name traditional creatures and customs in the community's own words** and keep kinship terms, forms of
   address and dialect consistent with the household shown.
7. **Family-friendly limits are stated in the bible** and apply to every episode.
8. **Say in the description that the work is fiction and the voices are synthetic**, and that festivals and
   sacred figures are shown with respect when they appear.
9. **When the user is the cultural authority, their correction outranks the script**; when they are not, ask
   for a reviewer from that community before publishing.

The specific rules of the season [series]:

- "Family-friendly: no gore, no child shown being harmed, no on-screen death. Loss is told by an elder, in
  the past tense, over fog or an empty object."
- "Respectful of Hindu and Muslim village life alike; both appear as ordinary homes … Festivals … are shown
  with affection; nobody's belief is the joke, and no faith defeats another."
- "No adult solves it … no priest, ojha, mantra or religious object is used as a weapon."
- Classic creatures "are used as the village's *name* for the thing; our plot decides what it really is"; most
  turn out to be a person with a wound, an examiner, a creditor, a teacher.
- A goddess's image in a festival scene is shown from the feet and the instrument upward, with a canopy
  hiding the face, and the description says "The puja and the goddess are shown with respect."
- Kinship terms mark the household (ঠাকুমা/দিদা in one, দাদি/আব্বা in another) and stay consistent within an
  episode, including in subtitles.

Rules for Islamic stories [notes; the operator's strict default for a separate channel]:

- Never depict Allah in any form; show His power only through sky, wind, light and nature. Do not depict
  prophets, angels or the Companions; tell their stories through landscape, objects, animals and narration.
  Ordinary people from parables and later history may be shown, respectfully, without invented names or
  backstory. Start a series with stories that have no prophet as a character.
- Source every line: quote verses from a checked edition and cite hadith by collection and number; keep
  quoted speech close to the verse's meaning; label weak material or leave it out.
- No synthesised Quran recitation; Arabic verses and dhikr appear only as on-screen text (check an Arabic
  font and right-to-left shaping first).
- Sound default: voice, ambient nature and wordless humming, no instruments (many viewers object to
  instrumental music).
- Disclose the AI voice in the description.
