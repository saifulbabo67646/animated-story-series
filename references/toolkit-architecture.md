# The toolkit ("house kit"): architecture, APIs, starting a new one, extending it safely

> Starter kit: the real toolkit described here is published at https://github.com/saifulbabo67646/bhuter-golpo-house-kit — clone it and copy its `house/` folder next to your episode folders to start from working code.

A series is made with one reusable toolkit that grows by a module per episode. This file describes the kit
that made the eight-episode series (`house/`, about 21,000 lines of Python: pycairo + numpy + Pillow + scipy,
ffmpeg for encoding, CPU only), what a kit for a different look must keep, and how several agents extend one
without breaking each other. API examples are copied or adapted from `house/README.md`, which is the full
reference when that folder is available.

Marks: [house] = from that kit or its measured runs; [general] = recommendation.

## 1. Layout

```
<series root>/
  house/                      the kit: a Python package AND a git repo
    gfx.py       canvas wrapper, colours, easing, noise         stage.py    moods, layers, SetBase, Wall, prop registry
    rig.py       CharacterSpec, skeleton solver, hands, face    sets*.py    parametric sets (registered by name)
    head.py      head in any view                               props*.py   props (registered by name)
    body.py      torso, limbs, cloth                            scene.py    Scene, lights, shadows, Renderer
    poses.py     pose library, gesture clips, walk planner      camera.py   2-D camera
    actor.py     Actor: a character on a timeline               cards.py    title / chapter / end cards
    staging.py   group walks                                    text.py     script shaping, subtitles, numerals, captions
    cast.py      default cast                                   sound*.py   synthesised ambience, SFX, music, mixer, mastering
    voice.py     lines.json, WAV loading, lip-sync              render.py   parallel chunk renderer
    episode.py   Episode / Shot pipeline + CLI                  epNN_kit.py per-episode additions (props + sets + clips)
    demo/        demo film, cast lineup, set / prop sheets, shadow test, sound test
    README.md    the API document; one "Added for episode N" section per episode
  stories/BIBLE.md, stories/epNN/{SCRIPT.md, voice/…}
  episodes/epNN-slug/{episode.py, common.py, cast.py, scNN.py, peek.py, sheets.py, thumb.py, youtube.md}
  research/{REFERENCE_ANALYSIS.md, CHANNEL_VOICES.md}
  .render.lock  .house.lock     empty files used with flock
```

How it grew [house, `git -C house log`]: one commit for "toolkit after ep02", then one or two commits per
episode, each adding **new modules** (`props_ep03.py`, `sets_ep03.py`, `sound_ep03.py`, `ep04_kit.py` …
`ep08_kit.py`) plus a README section. Across episodes 3–8 only one commit touched the shared core (a head
accessory: five lines in `head.py`, one in `rig.py`), and one prop bug was fixed in its own one-line commit.

## 2. Design decisions worth keeping in any kit

1. **A frame is a pure function of time.** "Nothing is simulated: a frame is a pure function of t, which is
   what lets chunks render in parallel." Every animation call takes `at=` (seconds from the start of the shot)
   and usually `dur=`. Secondary motion (cloth, pendulums, squash) is computed from the recent past of the
   same pure functions, not from stored state.
2. **Registries.** Sets, props, poses, clips, sounds, moods and voice FX register by name with a decorator
   (`@prop('name', …)`, `@pose('name')`, `@clip('name')`), so an episode module can add things without editing
   shared files, and scenes ask for things by name.
3. **Colours are daylight albedo; light is applied by the renderer.** The same cast and sets work by day, at
   dusk, at night and in fog (`MOODS`: day, dusk, night, fog_night, dawn, predawn).
4. **The shot list is code.** One decorated function per shot; a cursor (`s.t`) advances as lines are spoken;
   everything else is staged relative to the returned cues.
5. **Voice-driven timing with placeholders.** A line without a WAV "still works: its length is estimated (2.6
   Bengali words/s + pauses for punctuation), the mouth makes the shapes of its text, the track is silent".
   When takes arrive, shot lengths re-fit, "so stage against `c.t0`, `c.t1`, `c.at(0.5)` rather than literal
   seconds".
6. **Cheap looks before expensive renders.** One still, a contact sheet, a labelled peek of one scene, a
   640×360 preview, then the final.
7. **Measure the encoded result.** Loudness and true peak are checked with ffmpeg on the output.
8. **A demo that exercises everything** (`demo/make_demo.py`, sheets of every set and prop, a cast lineup, a
   shadow test, a sound test). It is the regression test and the thing a reviewer approves before episode 1.

## 3. What a minimal kit needs

| Part | Must do | House module |
|---|---|---|
| Rig | spec → proportions → skeleton for any view → drawing; hands with poses | `rig.py`, `head.py`, `body.py` |
| Poses and clips | held poses, layered gestures, planted-feet walk | `poses.py`, `actor.py`, `staging.py` |
| Faces and visemes | emotion vectors, blink, gaze, mouth from 4 numbers | `rig.py`, `head.py`, `voice.py` |
| Sets and props registries | named, parametric, with anchors and a walk band; props with state keys and grip points | `stage.py`, `sets*.py`, `props*.py` |
| Light and shadow | moods, lamp pools, wall and ground shadows, fog, grain | `scene.py`, `shadowplay.py` |
| Camera | cut, move, push-in, rack, shake, drift, framing of actors, clamped to the set | `camera.py` |
| Subtitles and cards | shaped native-script text + smaller translation line, safe zones, per-speaker colours; title / chapter / end cards; captions; count overlays | `text.py`, `cards.py` |
| Sound | ambience beds, one-shots, music, ducking mixer, voice FX, mastering | `sound*.py` |
| Episode / shot pipeline | shot registration, `say()`, timeline, still, sheet, CLI | `episode.py` |
| Renderer | parallel chunks streamed to the encoder, preview mode, memory report | `render.py` |

Character-side details (spec, views, expressions, poses, lip-sync) are in `character-consistency.md`.

## 4. Main APIs by example [house]

### An episode in 30 lines

```python
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                    # the folder that contains house/
from house import *

ep = Episode(HERE, title_bn='পাঁচ নম্বর ছায়া', title_en='The Fifth Shadow')     # reads voice/lines.json
ep.title_card(dur=4)

@ep.shot('room', set='tin_room', mood='night')
def room(s):                                      # s is a Shot: a Scene + a time cursor (s.t)
    s.fade_in(0.5)
    s.amb('room_night'); s.music('nostalgia', gain_db=-4)
    lamp = s.prop('lantern', 660, 590, lit=1.0, handle_up=False)
    tukai = s.actor('tukai', 770, 560, pose='sit_cross')         # names come from the cast
    thakuma = s.actor('thakuma', 550, 555, pose='sit_cross')
    s.shadow(tukai, lamp); s.shadow(thakuma, lamp)               # shadows on the wall
    s.cam.cut(x=640, y=380, zoom=1.0); s.cam.push_in((660, 480), zoom=1.5, at=0, dur=8)
    s.wait(0.8)
    c = s.say('t01', gesture=True)                # voice + subtitles + lip-sync; the cursor moves past the line
    thakuma.look(tukai, at=c.t0)
    c = s.say('th01', pause=0.6)
    tukai.react(c.t1, source=(1150, 260))         # flinch + terrified face + look + tremble
    s.sfx('sting', at=c.t1)
    s.fade_out(0.5)

ep.chapter('সেই রাতে', en='That night')
ep.end_card(next_title='তালা-দেওয়া ঘর')

if __name__ == '__main__':
    ep.main()
```

### The CLI every episode gets

```
python episode.py                 # final: 1280x720, 24 fps, H.264 CRF 20 + AAC 192k -> out/<name>.mp4
python episode.py --preview       # 640x360, CRF 26 veryfast, about 3x faster
python episode.py --timeline      # cut list with times; which voice lines are still missing
python episode.py --sheet 32      # contact sheet out/sheet.png        --still room:9.2   one frame
python episode.py --shots room    # only some shots                    --jobs 2 | --no-audio | --out x.mp4
python episode.py --requests      # voice/REQUESTS.md for generating voices by hand
```

The timeline prints each cue as `  <start>-<end>  [<speaker>] <id>: <text>`; `scripts/verify_episode.py`
parses exactly that, so keep the format if you write your own kit.

### How a real episode is organised

[house, `episodes/ep08-khata/`] 56 shots in 11 scene modules for a 10:16 film (48–61 shots per episode across
the series, so an average shot is about 10 s and most scenes cut every 5–10 s).

- `common.py`: creates the `Episode`, imports the kit modules the episode needs, loads `lines.json`, and
  defines what all scenes share: `say(s, id)` (applies the script's `pause_after`, the line's voice FX and a
  per-line gain trim), `lips(actor, cue)` (lip-sync an on-screen narrator), `resub()` (re-show a subtitle
  when a line runs over a cut), numeral styles, bed presets, staging helpers and the geography of the sets.
- `cast.py`: this episode's specs and variants (`EP_CAST`).
- `scNN.py`: one module per scene, `from common import *`, shots registered as `@ep.shot('sNN_name', …)`.
- `episode.py`: imports the scene modules in story order; `EP_ONLY=sc05,sc06` builds only some.
- `peek.py`: a labelled contact sheet of one module's shots straight from the kit, without rendering video:
  `python peek.py sc05 [shot …] [--every 1.0] [--at 3.2,4.0] [--big]`; prints each shot's cues.
- `sheets.py`: per-scene contact sheets cut from a rendered file with timestamps burnt in.
- `thumb.py`: the thumbnail staged as one or two extra shots and composed with Pillow.
- `remix.py` (ep07): rebuild only the soundtrack and mux it onto the already-rendered picture.

### Acting, sets, light, camera, sound (short forms)

```python
a = s.actor('didi', 400, 620)                          # or a spec; face=0, pose='stand', scale=1.0
a.walk_to(820, 600, at=0.5)                            # planted feet; returns the arrival time
a.face_to(2, at=12, dur=0.7)                           # turn through 3/4 and profile to the back
a.pose('sit_cross', at=3.2, dur=0.7)
a.gesture('point', at=4, hold=1.5, target=(1100, 260))
a.look(tukai, at=4.2); a.emote('scared', at=4.3); a.react(5.0, source=(1150, 260))
lantern = a.hold('lantern', 'r', lit=0.9, height=0.3); lantern.set('lit', 0.0, at=8, dur=0.2)

st = make_set('tin_room', 'night', door_open=True)     # st.anchors['mat'], st.walk, st.wall, st.width
lamp = s.prop('lantern', 660, 590, lit=1.0); lamp.set('lit', 0.0, at=5.0, dur=0.25)   # every state key is animatable

s.light(900, 300, color=WARM, radius=280)              # a free light
sh = s.shadow(tukai, lamp); sh.fade(0.0, at=9, dur=0.4)        # a wall shadow that vanishes
pup = s.puppet(didi); pup.release(4.0)                 # a shadow double that stops following its owner
s.fog(0.8, at=3, dur=4); s.ambient(0.3, at=6, dur=0.1) # fog rolls in; power cut
s.grade('sepia', 1.0)                                  # flashback; also 'memory', 'cool', 'warm'

s.cam.cut(x=640, y=372, zoom=1.0); s.cam.move(x=700, y=360, zoom=1.2, at=0, dur=6)
s.cam.push_in((1150, 260), zoom=1.9, at=10, dur=2); s.cam.rack(a_xy, b_xy, at=4, dur=0.5, zoom=1.4)
s.cam.shake(9, at=12, dur=0.7); s.cam.drift(3)
x, y, z = s.framing([tukai, thakuma], t=3, pad=80)     # a camera that frames these actors

s.amb('crickets', gain_db=-6); s.sfx('door_creak', at=2.0); s.music('dread', at=5, until=14)
s.say('n04', sub='top')                                # move a subtitle up when the clue is low in frame
s.count(3, pos); s.caption('মাঘ মাস, ১৯৯৬', 'A winter night, 1996')
```

Coordinates [house]: the frame is 1280×720 world units at zoom 1, y down; an actor's (x, y) is the ground
point under the pelvis; larger y is nearer the camera and drawn in front; keep feet inside the set's walk
band. Sets are 1280–3200 wide; the camera is clamped to the set.

Subtitles [house]: native-script line with a smaller translation line under it, inside the title-safe zone,
wrapped to two lines; narrator white, dialogue warm yellow in quotes, ghosts pale blue; an earlier cue in the
same zone is trimmed so subtitles never stack. Check your script's shaping engine first (for Bengali: Pillow
with raqm, `python -c "from PIL import features; print(features.check('raqm'))"`, and the fonts with
`fc-list :lang=bn family`); the same check applies to Arabic and other complex or right-to-left scripts.

Sound [house]: "Everything is synthesised, nothing sampled, no existing melodies", which avoids licensing
questions. The mixer ducks beds about 10 dB under speech (effects 3 dB) and masters to −16 LUFS with the true
peak ceiling at −2.0 dBTP before AAC.

## 5. Rendering and performance [house, measured]

`render.py`: the episode is cut into 120-frame chunks (never across a shot change), rendered by up to 3 forked
worker processes that share the built shots copy-on-write and stream raw frames straight into their own
ffmpeg (libx264, CRF 20, preset medium, yuv420p, 24 fps); chunks are concatenated and the mastered audio muxed
as AAC 192 kb/s. It reports speed and the peak resident memory of the whole process tree.

| What | Time | Peak RSS (all processes) |
|---|---|---|
| Demo, 72.7 s, 1280×720, 3 workers (12-thread laptop CPU, 4 GB cgroup) | 155 s = 128 s per minute of video (12.1 fps) | 1.84 GB |
| Same, `--preview` 640×360 | 50 s = 41 s per minute of video (44 fps) | 0.97 GB |
| Episode 1 final (12:23) | 22.6 min | 2.8 GB |
| Episode 6 (9:38), sharing the machine with another episode's agent | preview 6:48, final 40 min | – |

Rules of thumb that held: **about 2 minutes of render per minute of 720p on 3 CPU workers, about 2.8 GB peak**;
a preview costs about a third. One frame costs about 115 ms in one process. More than 3 workers did not help
on that CPU (2 fast cores) and would not fit the memory. What is slow: close-ups at high zoom and shots with
many shadow casters. File size: a ~10-minute 720p episode with film grain is large (episode 1: 388 MB; the
grain is most of the bitrate); the small chat preview is a separate encode (854 wide, CRF 30, about 16–19 MB
for 10 minutes).

Operational rules:

- **One render at a time per machine**: wrap every preview or final render in
  `flock <series root>/.render.lock <command>`. Single stills and peeks do not need it.
- **Measure memory on a short test before the first long render**; background jobs may run in a small cgroup
  (ours was ~4 GB shared with the agent itself). An exit 143 with no result usually means the OOM killer:
  resume the same session, do not restart.
- **Never queue as `mv old.mp4 out/ && flock … render`**: killing the queue while it waits still runs the
  `mv` and strands deliverables. Do the move inside the lock: `flock .render.lock sh -c 'mv … && render'`.
- **Sound-only fixes do not need a picture render**: rebuild the mix and mux it onto the rendered video
  (ep04, ep06, ep07 all did). Keep the previous file under `out/`.
- 2D on CPU is enough. A GPU pays only for shader-heavy, volumetric or 3D looks (see the `colab-gpu` skill).

## 6. Starting a kit for a different style

Keep (style-independent, copy the design): the pure-function-of-time rule; registries; the spec → drawing
separation and named variants; body-space poses with a continuous view angle (or an honest table of discrete
views); the shot/cue pipeline with placeholder durations; subtitles; the mixer and mastering targets; chunked
parallel rendering with preview mode; the CLI (`--timeline`, `--still`, `--sheet`, `--preview`); the demo and
the sheets; the README-as-API habit.

Replace (this is the look):

| Look | Replace | Notes [general] |
|---|---|---|
| Paper cut-out | part drawing → textured sprites with pivots; add a soft drop shadow per part and a paper grain that sticks to parts | discrete views; hide swaps in motion |
| Ink / ink-wash | fills → wash layers with soft masks; outline → variable-width strokes with a seeded wobble held 2–3 frames | render at 12 fps "on twos" inside a 24 fps file to get the hand-made cadence |
| Chibi / anime-ish | proportions table, head and eye drawing, hair as chunks | fewer in-betweens, stronger holds; mouth needs only 3 shapes |
| Silhouette / shadow play | everything drawn with the flat-silhouette path; sets as layered cut paper with back light | `flat=` and `shadowplay.py` already do this inside the house kit |
| Vertical 9:16 | frame size and safe zones; subtitles in the lower-middle third, clear of the Shorts UI (about the bottom 20 % and right 15 %); sets taller than wide; camera frames one or two characters | 540×960 was our default for Shorts; hook in the first 2 s |
| 3D or AI video | the drawing and rendering layers entirely | keep specs, sheets, the voice pipeline and all gates |

Order of work for a new kit [general, following what worked]: (1) canvas + one character standing; (2) the
turnaround and a walk across a blank set, looked at as sheets; (3) one set, one light, one prop in a hand;
(4) `say()` with a placeholder line, subtitles, lip flap; (5) a 30–60 s demo with sound, rendered in chunks
with the speed and memory printed; (6) the lineup sheet for review. Only then the first episode.

A first kit is not small: plan the toolkit as its own run that ends in a demo reel and a cast lineup the user
approves, in parallel with the bible and episode-1 script. When the user likes the demo but lists weak spots,
resume that session with a prioritised delta and require the fixes **in the library, not just in the demo**.

## 7. Extending the kit per episode, safely

The rules every episode brief repeats (they are what let two agents build two episodes at once):

1. **New things go in new modules** (`house/ep07_kit.py`, `house/sound_ep07.py`) that register through the
   existing registries. `house/__init__` does not import them; the episode imports what it needs. Nothing
   shared is rewritten.
2. **When a shared file must change**: take `flock <series root>/.house.lock`, re-read the file right before
   editing, keep the change small and backward-compatible, and commit inside the same lock
   (`git -C house -c user.name=epNN -c user.email=epNN@local commit -m "epNN: <what>"`). Commit **only your
   own files** when another agent has untracked work in the tree. Never revert or reformat someone else's
   change; if an import breaks, read `git -C house log` and `diff` before fixing.
3. **Document in the README, append-only**: a section "Added for episode N" listing sets (width, anchors,
   options), props (state keys, carry style), clips, sounds, voice FX, and "patterns worth copying" with the
   scene file where each is used. Record gotchas there too.
4. **Smoke-test old episodes before the final render**: from their folders, `python -c "import episode"` must
   still work (do not render them). The demo must still build.
5. **Make a test sheet of the new kit pieces** (`kit_sheet.py` / `test_kit.py` in the episode folder: every
   new set in its moods, every new prop in its states) and look at it before staging scenes with them.
6. **Put missing set pieces in the kit, reusable and documented, not hacked into the episode.**

Gotchas recorded so far [house]:

- Prop state names `glow` and `rot` clash with draw arguments: use `shine` / `tilt`.
- "Pass every state you will key later … to `s.prop(...)` with its start value – a state that is first
  created by `.set()` holds its first key from t=0."
- A set option called `name` clashes with `make_set`'s own argument.
- Two actors must not target each other in the same moment (A clings to B while B reaches for A); the kit
  now guards against it after it crashed a 22-minute final render.
- A lip-sync read one frame past the end of a clip and crashed the first preview of episode 2: run a preview
  of the whole film before the final, always.
- A prop animated the wrong way round for a whole episode (a pedal's head sank when it should rise) and was
  noticed only while composing the thumbnail: look at motion in a peek strip, not only at stills.
- A front layer of a set (a counter) hides actors standing behind it: check anchors against layers.
