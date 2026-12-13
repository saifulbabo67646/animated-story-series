# Character consistency: design, turnaround, acting, checks

The viewer forgives a simple drawing. They do not forgive a character who is a different person in the next
shot. This file is how to design a character once, encode it so it cannot drift, make it act, and prove with
sheets that it stayed the same through a 10-minute episode and a whole series.

**How to read the claims.** Two sources are mixed here and marked:

- **[house]** = taken from the toolkit that made the eight-episode series (`house/` in the series root; file
  and symbol are named so you can open them). Numbers marked [house] are the values in that code or measured
  in that production.
- **[craft]** = general animation practice, given as a recommendation. Not measured in our production; start
  from these values and adjust by looking.

The house rig is a flat 2D vector puppet drawn by code (pycairo). The method does not depend on that: section 8
maps every step to other looks and to 3D and AI-video routes.

Contents: 1 principle · 2 design spec · 3 turnaround · 4 expressions and acting · 5 poses and gestures ·
6 lip-sync · 7 checks and reviewer checklist · 8 other styles and routes · 9 known weak spots

---

## 1. The principle: a character is data, drawn by one function

Consistency fails when a character is redrawn, re-prompted or re-coloured per shot. Remove the opportunity:

1. **One spec per character**, a plain record of parameters (age, proportions, colours, costume layers, marks).
   No drawing code inside it.
2. **One drawing function** turns (spec, pose, view angle, face state) into pixels. Every shot of every
   episode calls that function. A shot may choose pose, view, expression, position, light. A shot may never
   choose a colour, a proportion or a costume part.
3. **Variants are named specs**, derived from the base by a copy-with-changes, declared in one cast file per
   episode. "Abba with his cap on" is a spec, not a flag set in a scene.
4. **Sheets prove it.** A lineup, a turnaround and an expression sheet are rendered from the same specs and
   looked at before any scene is staged, and again when the kit changes.

[house] This is `CharacterSpec` + `Dims` + `solve()` + `draw_character()` in `house/rig.py`, the default cast
in `house/cast.py`, per-episode casts in `episodes/epNN-*/cast.py`, and the sheet in
`house/demo/make_lineup.py` → `house/demo/cast_lineup.png`. A frame is a pure function of time, so the same
inputs always give the same drawing, in any render order.

---

## 2. Design spec

Write the spec in words first (template: `templates/character_spec.example.py`), then encode it.

### 2.1 Shape language [craft]

Give each character one dominant shape and keep it in head, torso and hands: round (soft, young, kind),
square (solid, stubborn, dependable), triangle (sharp, quick, dangerous; inverted = heroic, upright =
unstable or sly). Build the cast from contrasts: if the lead child is round, make the elder tall and
rectangular and the threat thin and triangular. One sentence per character is enough: "Thakuma: a small soft
rectangle wrapped in white; the only hard shape on her is her round glasses."

[house] The rig expresses shape with three numbers on top of the age preset: `build` (width, 0.8 thin … 1.25
stout), `limb` (limb length), `head` (head size). The tall shadow figure is `height=390, build=0.62,
limb=1.22, head=0.78` against a normal adult's `300 / 1.0 / 1.0 / 1.0`; the veiled bride is `height=312,
build=0.86, limb=1.08` (`house/cast.py`). Small changes in these three read strongly in silhouette.

### 2.2 Proportions in head units, by age

Measure a figure in heads (total height ÷ head height). Age is read from this ratio before any detail.

| Age | [craft] natural | [craft] typical cartoon | [house] `AGES` heads | [house] height (world units, frame 720 high) | [house] limb thickness × |
|---|---|---|---|---|---|
| small child (~7: `tot`; a real toddler is ~4 heads) | 5.5–6 | 2–3 | 2.95 | 172 | 1.22 |
| child (~11: `child`) | 6–6.5 | 3–3.5 | 3.25 | 214 | 1.12 |
| teen (~14: `teen`) | 7 | 3.5–4.5 | 3.60 | 256 | 1.02 |
| adult | 7.5–8 | 4–6 | 3.95 | 300 | 1.00 |
| elder | 7–7.5 (stoop) | a little under the adult | 3.80 | 280 | 1.00 |

Rules that keep ages apart [craft, and what `AGES`/`Dims` in `house/rig.py` do]:

- The younger, the bigger the head ratio, the shorter the legs, the thicker the limbs relative to length, the
  bigger the hands relative to the arm ([house] children's hands are ×1.08).
- Legs are about half of ground-to-chin in every age in the house rig (`leg = body * 0.50`); a taller, leggier
  figure gets it from `limb`, not from a new skeleton.
- An elder is shorter than the adult and never straight: [house] the idle adds a forward lean of 4°, a small
  nod, raised shoulders and softer elbows for `age='elder'` (`house/actor.py`, `_compute`).
- Fix the **height chart** once: every character's top-of-head against one adult. In the house cast the
  7-year-old reaches 57 % of an adult, the 11-year-old 71 %, the teen 85 %, the elder 93 %. The chart is part
  of the bible; a new episode's cast is placed on it before staging.

All derived lengths (thigh, shin, torso, neck, arms, hand, foot, widths) come from the spec through one
function ([house] `Dims.__init__`). Never set a limb length in a scene.

### 2.3 Silhouette test [craft]

Fill the character solid black. You must still tell (a) who it is among the cast and (b) what the pose says.

- Give each character one thing that changes the outline: a bun, a braid, pigtails, a bald crown with a fringe,
  a monkey cap with a bobble, a veil, a shawl's triangle, a walking stick. [house] every family member in
  `house/cast.py` differs in head-top outline (cap, braid, short hair, bun, side part, veil over bun, bald).
- Heights and widths must differ too. Line the cast up; if two silhouettes could swap, change one.
- For poses: hands clear of the torso, a gap between arm and body, the prop outside the body outline.
- [house] Ghosts that are *only* silhouette use the same rig with `flat=(r, g, b)` (the whole figure in one
  colour) so they move like a person but read as a shape; eyes come from `eye_glow`.

### 2.4 Palette with exact colours

- Colours live in the spec as exact RGB and mean **daylight albedo** [house]: "Colours are (r, g, b) 0–255
  daylight albedo. The renderer multiplies by the mood's ambient light and adds the lamp pools, so the same
  cast works by day, at dusk, at night and in fog" (`house/README.md`). Never bake lighting, time of day or
  mood into a character colour; that is how a character ends up with three different sweaters.
- Per character [craft]: skin, hair, one main garment colour (largest area), one secondary, one small
  saturated accent. Example [house] `ma`: blouse `(150, 44, 54)`, sari `(64, 118, 124)`, border accent
  `(214, 170, 70)`; `tukai`: sweater `(198, 152, 62)`, trim `(150, 96, 40)`, half-pants `(64, 74, 108)`, cap
  `(58, 120, 92)`.
- Skin tones are named presets, not ad-hoc values [house]: `SKIN = fair (236,186,142), wheat (224,170,124),
  brown (198,142,100), dark (160,108,74), ghost (150,176,192), pale (206,212,214)`.
- Within one shot no two characters share a main garment hue [craft]; decide this on the lineup sheet.
- Keep one colour family for "not alive": [house] ghosts are cold, pale or flat dark, self-lit ghosts are
  drawn 60 % desaturated (`GHOST_DESAT = 0.6`) and their own light is scaled to 0.55 (`scene.ghost_light`)
  because a full-strength self-lit figure rendered "very bright and almost white next to the lanterns" in
  episode 1.
- Check values, not only hues [craft]: squint at the lineup in greyscale; main characters must separate from
  each background mood they appear in.

### 2.5 Costume layers and distinguishing marks

Describe costume as ordered layers, each one field of the spec, so a variant changes one layer:

| Layer | [house] spec fields |
|---|---|
| body | `skin`, `age`, `height`, `build`, `limb`, `head` |
| hair | `hair` (short, side_part, bun, braid, long, pigtails, bald, wet), `hair_col` |
| base garments | `top` + `top_col` + `trim_col` + `sleeves`; `bottom` + `bottom_col` + `border_col` |
| drape | `pallu`, `ghomta` (veil, 0..1), `shawl`, `orna` |
| feet | `feet` (bare, sandal, shoe) |
| accessories and marks | `extras`: glasses, monkey_cap, hood, tupi, tiki, moustache, beard, bindi, sindoor, muffler, ribbons, bangles, alta, blush … |
| non-human | `eyes` (normal, hollow, none), `eye_glow`, `glow`, `flat`, `outline`, `self_light`, `alpha` |

- **One distinguishing mark per character that survives a medium shot** [craft]: glasses, a moustache, a
  coloured cap, a border colour. It must be visible from at least front, 3/4 and profile; decide what stands
  in for it from behind (the cap, the bun, the braid).
- **Variants** [house]: `spec.but(**changes)` returns a modified copy. Episode 2's father is one base spec and
  three variants (`episodes/ep02-bhag/cast.py`): `abba_cap` (adds the cap for the market), `abba_ride`
  (pajama instead of lungi, cap), `abba_old` (thirty years on: `age='elder'`, bald with grey fringe, glasses,
  a greyer shawl). Skin, beard, moustache and build stay, so he is recognised at once. Rule: when a character
  changes age or clothes, keep at least two of {silhouette feature, main colour, facial mark}.
- **Reuse across the series** [house]: a recurring type is a base spec re-dressed, e.g.
  `dadi = CAST['thakuma'].but(name='dadi', border_col=(40, 92, 70), shawl=(150, 140, 120), seed=43)`.

### 2.6 Encoding the spec in code

What the record needs (see `templates/character_spec.example.py`; [house] `CharacterSpec` in `house/rig.py`):

- identity: `name` (also the key that ties a voice speaker to the on-screen actor for lip-sync), `seed`;
- proportion inputs only (age preset + 3–4 factors); everything else is derived;
- colours as exact tuples; costume as enumerated layer names, never free drawing callbacks per character;
- a copy-with-changes method; specs are otherwise treated as immutable;
- a registry (`CAST`) so scenes ask for characters by name: `s.actor('tukai', 770, 560, pose='sit_cross')`.

The `seed` matters more than it looks [house]: each actor's seed offsets the phase of its blinks, breathing
and idle sway (`house/actor.py`: `self.seed`, `_blink`, `_compute`), so two characters never blink or breathe
in unison, yet each one is the same in every render.

What a scene may set: position, facing, pose, gestures, gaze, emotion, held props, light. If you find a scene
overriding `top_col` or scaling a head, stop and make a named variant instead.

---

## 3. Model sheet and turnaround

### 3.1 The views

A model sheet shows the character standing neutral at **front, 3/4 front, side (profile), 3/4 back, back**,
plus head-only **up-tilt and down-tilt**, on one ground line with horizontal guides through: top of head, eye
line, chin, shoulder, waist/hip, knee, ground [craft]. The guides are the point: every view must hit them.

[house] The rig does not store views. The body has one continuous turntable angle `face` in quarter turns:
0 front, ±0.5 three-quarter, ±1 profile (screen right / left), ±1.5 three-quarter back, ±2 back; "any value in
between is drawn, so a turn passes through every view" (`house/README.md`, `solve()` in `house/rig.py`). Head
yaw uses the same unit, relative to the body. A turnaround row is therefore four calls
(`Actor(spec, x, y, face=f)` for f in 0, 0.5, 1, 2; `house/demo/make_lineup.py` band 2).

### 3.2 How a continuous view angle is driven

Poses are authored once, in **body space** (as seen from the front), and projected for the current view
[house, `house/rig.py`]:

- Body: with `c, sn = cos, sin(face · 90°)`, a point that is `u` to the character's side and `fw` forward
  lands at screen `x = u·c + fw·sn`; its depth toward the camera is `fw·c − u·sn` (`_bone`). Shoulders, hips
  and feet therefore swap sides and overlap as the body turns, with no special cases.
- Torso: an elliptical column whose half-width on screen is `hypot(shoulder_half_width · c, chest_half_depth ·
  sn)` (`sk.tw`), so the body narrows smoothly toward the profile instead of switching drawings.
- Depth shows as a small vertical offset (`DEPTH_Y = 0.22`): in profile the far foot sits a little higher than
  the near one, which is what makes a side view read as standing on ground rather than on a line.
- Head (`house/head.py`): "a ball with a flatter face plane. A feature that sits `a` head-radii to the side of
  the face's centre line and `F` radii in front of the head's axis lands at `x = a·cos ψ + F·sin ψ`." Eyes
  (`F = 0.68`, half-spacing `a = 0.40`), brows, mouth, glasses and hairline slide across the skull, squeeze,
  and disappear behind the far edge; toward profile the silhouette grows a jaw and a nose; from behind it is
  hair, bun, cap or veil.
- Limb direction out of the picture plane comes from two pose keys per bone, not from new drawings: `fs_*`
  (length factor: < 1 = foreshortened, pointing at or away from the camera) and `ph_*` (swing forward/back, the
  walk's axis). Gestures with a target (point, reach, hold, cling) are solved in **screen space** so the hand
  hits the target from any view.

If you build a different rig, copy the idea, not the code: one continuous angle, features placed by a formula
of that angle, depth computed and used for layering.

### 3.3 What must stay invariant across views

Check each on the turnaround sheet with the guides:

1. **Height and head size.** Total height and head height do not change with the angle. ([house] the skull is
   allowed 4 % more width in profile for the back of the head; nothing else changes.)
2. **Eye line.** Eyes sit at the same height on the head in every view ([house] `ey = (0.10 + 0.16·nod)·ry`
   for both eyes in `eye_geo`); only x and width change. A profile whose eye sits higher than the front view's
   is the most common model-sheet error [craft].
3. **Hairline and face area.** Define the face as an angular window on the skull, not as a shape per view
   ([house] `MASK = 64°` half-angle from the front, opening by `MASK_SIDE = 22°` toward profile "so the face
   keeps its share of the head").
4. **Volumes.** Torso and head keep their volume: narrower in profile only by the depth/width ratio you chose;
   a character must not get fat or thin while turning.
5. **Costume borders and hems.** They are attached to anatomy, not to the screen ([house] skirts "are rebuilt
   every frame from the hips, knees and ankles… The sari border, pleats, lungi checks and dhuti folds ride on
   the same hem points", `_draw_skirt` in `house/body.py`). Collars, buttons and the pallu live on the front
   of the torso column and slide round with it; the pallu end, braid and shawl point live on the back.
6. **Asymmetries stay on their side.** A side parting, a pallu over one shoulder, a bag strap, a watch: `_l`
   and `_r` are the character's own sides in body space ([house] `_l` = screen-left of the front view = the
   character's right). **Never mirror a drawing to get the other profile** [craft]; mirror the *pose*
   ([house] `poses.mirror`) and let the rig draw the other side.
7. **Marks and accessories are anchored to features.** [house] glasses are drawn from the eye geometry and
   their temple arm runs back to the near ear (`_glasses`); the bindi rides the face plane; the moustache and
   beard are drawn in the mouth's frame; the bun travels from the crown (front view, so it reads) to the back
   of the head (`bun_pos`).
8. **Colours** are identical in every view; only the "far limb a shade darker" rule changes values
   ([house] `house/body.py`).

### 3.4 Up and down tilt

[house] Pitch is one key, `nod`: it shifts the eyes (0.16 of the head radius per unit), mouth (0.14) and nose
down the face. That is enough for nods, looking down at a book and looking up at a tall figure in this style.

[craft] For a stronger tilt, or a more dimensional style, the sheet must show: **down-tilt** = features move
down and compress vertically, more crown and hair visible, ears rise relative to the eyes, the chin overlaps
the neck; **up-tilt** = features move up, the underside of the jaw shows, ears drop below the eye line, the
crown shrinks. Draw both for front and 3/4. Tilt the head on the neck (`tilt`) separately from pitch: a few
degrees of sideways tilt is the cheapest way to make a face look alive.

### 3.5 Classic breakages and how to prevent them

| Breakage | Cause | Prevention |
|---|---|---|
| An ear, a hand or a hair part **flips sides** at one angle mid-turn | A part is assigned to "left/right" or "near/far" by a sign test, so it jumps when the sign changes | Make position and visibility continuous in the angle; let a part reach zero width or go fully behind another *before* it changes layer. [house] ears are drawn behind the skull until their depth passes 0.3, then on top of the hair (`_ears`); this still leaves one visible pop, listed as a known weak spot. Render the turn as a filmstrip and look. |
| Arms or legs **swap depth order** (pop in front of / behind the torso) | Draw order decided per view | Sort by the solved depth every frame. [house] arms are split into back/front by `sk.az` and sorted, legs by `sk.lz` (`draw_character`, `_draw_legs`); a pose can force it (`arm_l_z='front'|'back'`, e.g. `hands_behind`), and seated poses set `legs_front`. |
| **Costume borders jump** between views | Border drawn as a separate shape per view | Tie borders to the garment's own control points (3.3-5). |
| Asymmetric design **mirrors** (parting changes side, strap changes shoulder) | Profile drawn once and flipped | Never mirror art; author in body space. |
| **Head changes size** or the face slides off the head at 3/4 | Features placed in screen space | Place features on the head model and clip them to the head outline ([house] `cv.clip(ellipse=…)` around `_features`). |
| Far eye or far mouth corner floats outside the face in profile | No visibility rule | [house] an eye's width factor is `cos(ψ ± 24°)^0.8 / 0.93`, zero when the cosine is ≤ 0, and it is not drawn below 0.12; the far half of the mouth collapses onto the lip centre in profile (`vis_f`); the mouth is gone past the profile (`fv`). |
| A face in **3/4 back view is only hair** | True of any simple head model | Do not stage dialogue in 3/4 back. Turn the body away and the head back over the shoulder ([house] clip `look_back`, `head_turn(yaw=1)`). |
| Palm and back of the hand look the same | Hand drawn as one shape | Draw each hand pose with a palm side and a back ([house] `draw_hand(..., back=True)`); note the house `fist` and `grip` backs still look alike. |
| Feet slide during a turn on the spot | Body angle animated, feet not | [house] while turning, the feet step round alternately with a small lift and the pelvis dips (`_compute`, "turning on the spot"). |

### 3.6 Turn timing

[house] `a.face_to(2, at=12, dur=0.7)` turns the short way round; "about 0.35 s per quarter turn looks
natural; the feet shuffle round, hair and cloth trail". [craft] Lead a turn with the eyes, then the head, then
shoulders, then hips, each 2–4 frames after the last; in the house rig do it by keying `look()` a few frames
before `face_to()`.

---

## 4. Expression sheet and acting

### 4.1 The parameters of a face

Do not store expressions as drawings. Store them as a small vector and blend. [house] `EMOTIONS` in
`house/rig.py` is 12 numbers per emotion:

`eye_open, eye_size, pupil, lid (upper lid drop), lid_low (lower lid rise), brow_y, brow_tilt, smile,
mouth_open, mouth_wide, sweat, jitter`

| Emotion [house] | Eyes | Brows | Mouth | Extra |
|---|---|---|---|---|
| neutral | open 1.0 | level | faint smile 0.2 | |
| happy | 0.92, lower lid up 0.40 | up 0.18 | smile 1.0, a little open, wide | |
| scared | open 1.20, bigger, pupil 0.74 | up 0.38, inner ends up 0.60 | corners down −0.55, small open, pursed | sweat 0.5, pupil jitter 0.3 |
| terrified | open 1.34, size 1.26, pupil 0.48 | up 0.62, tilt 0.85 | −0.80, open 0.85 | sweat 1.0, jitter 1.0; **no blinking** |
| sad | 0.80, upper lid 0.24 | inner ends up 0.78 | −0.85 | |
| suspicious | 0.60, upper lid 0.40, lower 0.30 | down −0.28, inner ends down −0.50 | −0.30 | |
| sleepy | 0.50, upper lid 0.55 | slightly down | flat | |
| angry | 0.86, lid 0.20 | down −0.34, tilt −0.85 | −0.70 | |
| surprised | 1.30, size 1.16, pupil 0.80 | up 0.62 | open 0.50, round | |
| asleep | closed | relaxed | faint smile | |
| blank | 1.05, pupil 0.85 | level | flat −0.05 | the ghost child's default |

Any call can tweak one number: `a.emote('happy', at, smile=0.5, brow_y=-0.2)`. The sheet is one row of heads
(`make_lineup.py` band 6). **Render the expression sheet for every lead, not for one generic head**: glasses,
caps, veils and moustaches hide brows and mouths, and you need to know which emotions still read on whom.

[craft] What reads, in order: brows (angle of the inner ends decides angry vs sad vs afraid) → eyelids (upper
lid cutting the iris = tired, sly, angry; white above the iris = fear; lower lid pushed up = a real smile) →
pupil size (small = shock) → mouth corners → jaw. If an expression does not read at thumbnail size, push the
brows before anything else.

[craft] Emotions worth adding to the same parameter space when a story needs them (recipes to start from,
untested in our production): *disgust* (one-sided: `lid 0.3, lid_low 0.4, brow_tilt −0.4, smile −0.5,
mouth_wide 0.4`), *smug* (`eye_open 0.7, lid 0.35, brow_y 0.15, smile 0.6`, head tilted back), *pleading*
(`eye_size 1.15, brow_tilt 0.9, brow_y 0.3, smile −0.3`, head down, eyes up), *determined* (`eye_open 0.85,
brow_y −0.2, brow_tilt −0.4, smile −0.15`, pressed lips), *shy* (`eye_open 0.8, lid 0.2, smile 0.4`, blush,
gaze down and away).

### 4.2 The body is half of the expression

A face on a neutral body reads as a mask. Pair every emotion with a body recipe (keys are [house] rig pose
keys; the values are [craft] starting points except where a house clip is named):

| Emotion | Head | Shoulders / spine | Hands |
|---|---|---|---|
| happy | tilt 3–6°, small nod up | open chest, slight lean back | open, away from body |
| scared | pulled back and down, eyes locked on the source | `shrug` 0.6–1.0, lean away | fists near chest, `hug_self`, `cling` |
| terrified | [house] `react()`: `flinch` clip + terrified face + look at source + `tremble` | shoulders to 1.0 within 0.08 s | arms jerk in, hands flash open then fist |
| sad | nod down 0.2–0.3, slow | shoulders dropped (`shrug` < 0), spine curved | hanging, or in the lap |
| suspicious | head turned 3/4 away, eyes back to the target | one shoulder forward | `arms_crossed`, `hands_hips` |
| angry | head forward and down, eyes up | square, lean in | fists, `hands_hips`, `raise_hand` with `wag` |
| sleepy | nods, slow blinks | slumped | rubbing eyes, limp |
| surprised | head back, quick | straight up, then settle | hands open, `cover_mouth` |

### 4.3 Asymmetry, eye-darts, blinks

- **Asymmetry** [craft]: a perfectly symmetric face and stance look dead. Offset something on every held
  expression: head tilt 3–8°, gaze off-centre, one shoulder higher, one brow 10–20 % higher, a one-sided
  smile. [house] the face parameters are symmetric (both brows share `brow_y`/`brow_tilt`), so asymmetry in
  this kit comes from `tilt`, `sh_tilt`, `look()` and one-handed gestures; add per-side brow keys if you
  build a new rig.
- **Eye-darts** [craft]: eyes move in jumps of 1–2 frames, then hold 0.3–1.5 s; they never glide (unless
  following something). Eyes arrive first, the head follows. Dart away to think, dart to the door before
  saying something secret. [house] `a.look(target, at, dur=0.3, head=0.75)`: `head` is the share of the turn
  the head takes, the eyes do the rest, and the neck is limited to 0.92 of a quarter turn; for a dart use
  `dur≈0.06–0.1, head=0`. With no look keyed, the gaze drifts slowly by itself (±0.25) so a held face is
  never frozen.
- **Blinks** [house, `Actor._blink`]: automatic, one per 3.3 s window at a per-character random offset, 0.15 s
  down-and-up (about 4 frames at 24 fps); suppressed when `eye_open > 1.25` (terror and surprise stare);
  `a.blink(at)` adds one by hand. [craft] place manual blinks where a real person blinks: on a head turn, on a
  change of gaze, just before answering, and a double blink for disbelief. A character who never blinks reads
  as inhuman: use that for the ghost, never by accident for the lead.

### 4.4 Acting a line: anticipation → action → settle

For each spoken line decide **one** idea for the body. Then time it in three parts [craft]:

1. **Anticipation** (0.1–0.4 s before the line): breath in (shoulders up a little), eyes go to the listener,
   a small move opposite to the gesture that is coming.
2. **Action**: the gesture hits on the stressed word, 2–3 frames *before* the sound of it. Speech gestures
   are small; save big ones for one line per scene.
3. **Settle**: overshoot a little and come back, then hold. Do not return to neutral between lines of the same
   speech; move from one held pose to the next.

[house] How the kit supports this:

- `c = s.say('t01', gesture=True)` plays the line, adds subtitles and lip-sync, and returns a `Cue`; stage
  everything against `c.t0`, `c.t1`, `c.at(0.5)` "rather than literal seconds", because shot lengths re-fit
  when the real voice takes arrive.
- `gesture=True` layers the `talk` clip: a small hand beat whose lift follows the voice's loudness envelope,
  plus a slight nod with each stress (`house/poses.py`, `talk`).
- Pose changes have **overlapping action** built in: when `a.pose(...)` is keyed, the shoulder starts 0.03 s
  late, the elbow 0.07 s and the wrist and hand 0.10 s late, elbow and wrist with an overshooting ease; the
  head lags 0.05 s (`_DELAY` in `house/actor.py`). A body that arrives all at once looks mechanical.
- Squash on fast head moves is automatic and small (from the head's vertical acceleration, clamped to
  −0.07…+0.09; `Actor.state`).
- `point` settles with a damped wobble and leans the body toward the target (`poses.point_at`).

### 4.5 Listening and group reactions

A two-shot where only the speaker moves is the "static bust" look this pipeline exists to beat.

- **Listener** [craft]: looks at the speaker within 0.1–0.3 s of the line starting; nods or blinks at phrase
  ends; reacts 4–8 frames after the trigger word, never on it; shifts weight once in a long speech.
  [house] `thakuma.look(tukai, at=c.t0)`; `tukai.react(c.t1, source=(1150, 260))`; `a.gesture('nod', at=…)`.
- **Group reaction** [craft]: stagger the starts by 2–6 frames; order by character (the small child first and
  biggest, the elder last and smallest); give each a different shape (one covers the mouth, one grabs an arm,
  one only widens the eyes); everyone looks at the same source. The one who does *not* react is a storytelling
  device (the one who knows, or the one who is not alive).
  [house] `react(at, source, strength=…, tremble=…)` per actor with different `at` and `strength`;
  `cover_mouth(both=True)`; `cling(target=other_actor, point='hip_l')`.
- [house] `flinch` timings to copy when you write your own reaction (`poses.flinch`): shoulders up within
  0.08 s, arms in within 0.16 s with overshoot, a hop up and down in 0.26 s, recoil away from the source
  settling over 0.45 s, then `tremble` from +0.3 s. Fast in, slow out.
- [house] Rule from the series bible, good for any genre: "the sting lands *after* the word, never on it".
  [craft] Extend it to the picture: word, then sting, then reaction, a few frames apart, never all three on
  one frame.

---

## 5. Pose and gesture library

### 5.1 Principles [craft]

- **Line of action.** One curve through head, spine and the weight-bearing leg. C or S, never a ruler.
  [house] the cheap levers are `lean`, `sh_tilt`, `neck`, `tilt`, `nod`.
- **Weight.** The pelvis sits over the supporting foot; hips tilt down toward the free leg and the shoulders
  tilt the other way (**contrapposto**). A standing pose with level hips and level shoulders is a mannequin.
- **Twinning.** Never give both arms (or two characters) the same angles at the same time. Offset angles by
  10–15° and timing by 2–3 frames. [house] several stock poses are deliberately asymmetric by a few degrees
  (`sit_cross`: hips −84/+82, knees 160/−158, feet −66/+72), and `arms_crossed` uses a flat hand on one side
  and a fist on the other.
- **Readable hands.** At a medium shot a hand is a mitten with a thumb: the *pose of the mitten* carries the
  meaning. [house] seven hand poses, each with palm side and back (`HAND_POSES` in `house/rig.py`): `open`,
  `flat`, `wave`, `fist` ("tight ball: knuckle bumps, thumb locked across"), `grip` ("hollow hand: a gap for
  the handle, fingers curled over it, thumb opposing"), `point`, `pinch`. Check on the sheet that fist, grip
  and point cannot be confused at the size they will appear; episode 4's ticket-holding hand "looks like
  pointing" because nobody checked.
- **Author once, in body space.** A pose is a small dict of joint values; missing keys mean default
  ([house] `POSE_DEFAULTS`). The same pose then works in every view. "Check a new pose with
  `Actor(spec, x, y, face=f, pose='mine')` for f in 0, 0.5, 1, 2 before using it."

### 5.2 What a minimal library needs, and the house entries

[house] all in `house/poses.py` unless noted; `POSES` are held poses, `CLIPS` are time-dependent gestures
layered on top (`a.gesture(name, at, hold, **params)`), blended in and out.

| Need | House entry | Notes worth copying |
|---|---|---|
| idle with breathing | automatic in `Actor._compute` | breathing = 3.6 s sine on shoulders; idle = trunk sway from two sines (6.3 s and 2.9 s) + head drift, ×1.6 when seated ("a seated body is never bolt upright"); channel `idle`/`breath` can be keyed to 0 (a ghost that does not breathe) |
| stand variants | `stand`, `stand_shy`, `hands_behind`, `hands_hips`, `arms_crossed`, `hug_self`, `arms_up` | change the stance per character and per scene; nobody stands in `stand` for a whole shot |
| walk / run / sneak | `WalkPlan`, `GAITS`; `a.walk_to(x, y, at, run=, sneak=, via=, then_face=, carry=)` | see 5.3 |
| floor sits | `sit_cross(hands='knees'|'lap')`, `hug_knees`, `squat`, `kneel` | see 5.4 |
| chair / bed edge | `sit_chair(seat=62)` (mora 44, bed ~110); `face=±1` for the side view | short legs dangle when the seat is high |
| lying | `lie_quilt` (+ `Scene.tuck_in`: body under the quilt, head and fists above its edge), `lie_flat` | |
| carry / hold | `a.hold(prop, 'l'|'r', height=, style=, carry=)`; clip `hold` | see 5.5 |
| point / reach / touch | `point`, `reach`, `raise_hand`, `measure` | target = point, actor, `(actor, 'point')` or `t -> (x, y)` |
| fear and comfort | `flinch`, `cover_mouth`, `cling`, `tremble`, `hug_self`, `rub_hands`, `tuck` (hands inside the shawl), `warm_hands` (`house/ep06_kit.py`) | |
| head | `nod`, `shake_head`, `head_turn`, `look_back` | |
| speech | `talk` | follows the voice envelope |
| business | `strike_match` (two strokes, the first fails, flare, carry the flame to a wick: returns cue times for sound and light) | one well-observed piece of hand business sells the whole cast as alive |
| special locomotion | `pedal`, `perch` (`house/ride.py`), `hop` (`house/ep07_kit.py`) | added per episode as new modules |

**Hug** is not in the house library. Build it as two one-sided actions: the smaller character `cling`s to a
point on the other; the larger one `reach`es to a fixed point on the first one's back. [house] "Two actors must
not target each other at once (A clings to B while B reaches for A recurses) - give one of them a fixed point."

### 5.3 Walks with planted feet

The rule for any style [craft]: **a foot on the ground does not move on the ground.** A walk cycle slid across
the screen at the wrong speed is the most visible amateur error.

[house] `WalkPlan` (`house/poses.py`) plans footfalls instead of cycling: "a half step out of the stance, full
steps, a closing step into the stance at the target. A foot on the ground keeps its world point… (measured
slide 0.00 px; the ankle of the 2-bone leg lands within 2 px of the plan)."

| Gait [house `GAITS`] | reach (× height) | stance share | foot lift | body bob | lean | arm swing | cadence (cycles/s) |
|---|---|---|---|---|---|---|---|
| walk | 0.125 | 0.55 | 0.050 | 0.014 | 3.5° | 26° | 1.55 |
| run | 0.190 | 0.36 | 0.110 | 0.045 | 13° | 46° (elbows bent 82°) | 2.6 |
| sneak | 0.100 | 0.56 | 0.070 | 0.012 | 10° | 10° | 0.9 |

- The pelvis is lowest when both feet are down (walk) and highest in the flight phase (run); it is also
  limited by leg reach, "which is what makes the body sink into a long stride".
- Arms swing against the legs; a carrying arm is excluded (`carry='r'`). Shoulders counter-tilt 2.5°.
- Speed follows age: children ×1.15, elders ×0.9 (`default_speed`).
- The body faces along the path: ±1 across the screen, 0 toward camera, 2 away, 3/4 on diagonals; walking up
  the screen shrinks the character (`depth_scale = 0.0016` per world unit) and depth-sorts it behind others.
- Groups (`house/staging.py`): `walk_together` staggers departures, keeps a gap, bends paths round people;
  `walk_behind` follows the leader's path. Nobody walks through anybody.
- Known limits: "Cadence is on the brisk side; there are no backward or sideways steps (turn first), and
  stairs are walked as flat ground."

### 5.4 Sits that do not look stiff

Episode 1's report: "some poses look stiff (the cross-legged sits, Thakuma's arms in close-ups)". The fix in
episode 2 is the general recipe: **drop the pelvis, lean the trunk, drop the shoulders, tip the head, soften
the elbows, and keep the idle running** ([house] `sit_cross`: `pelvis=0.12, lean=4, shrug=-0.15, nod=0.06`,
"a body at rest rather than a statue"; seated idle ×1.6).

- Sitting down and standing up blend joint positions; "feet stay where they are, and long cloth settles into
  a pool on the floor" (`a.pose('sit_cross', at, dur=0.8)`).
- Hands need a home: on the knees, in the lap, round the shins, on a prop ([house] IK reach targets inside
  the pose: `reach_l=('kn_l', 0.04, -0.05)`; they follow the body as it sways).
- [craft] Vary sits by character: the child hugs knees or fidgets, the elder sits heavy and leans on a hand,
  the teen sits sideways. Three people in identical `sit_cross` is twinning at group scale.
- Check floor sits in the view you will use: [house] "cross-legged sitting in pure profile is approximate".

### 5.5 Holding and carrying: grip points

A held object must be *in* the hand, not pasted over it.

[house] Every carryable prop declares a **grip point** in its own coordinates (`@prop('tiffin', w=40, h=50,
grip=(0, -50), carry='hang', arm='hang', hand='grip')`). `a.hold()` pins that point to the hand's attach point
(`Skel.grip(k, pose)`: 0.5 of the hand length for a grip, 0.95 for a pinch, 0.56 for open/flat) and the hand
is drawn in two layers with the prop between them: palm and thumb, then the object, then the curled fingers.

- How the object follows the hand: `'hang'` (lantern, bucket: a damped pendulum driven by the sideways
  acceleration of the grip point, so it swings with the walk), `'rigid'` (match: turns with the wrist),
  `'upright'` (cup, glass, notebook, umbrella: stays vertical).
- Arm styles: `'hang'` (by the thigh), `'side'` (held out to light the way), `'up'` (fist by the shoulder),
  `'chest'` (in front of the chest; `height=1` = at the mouth), `'high'` (above the head).
- A prop that gives light lights the scene from the hand; give faces a fill that `follow=`s the lantern in fog.
- Staging rule from episode 8: a held notebook covered the speaker's face; hold props with a low `style` or a
  smaller `scale` in dialogue shots, and check the face on the contact sheet.
- A prop sheet marks each grip point (a pink ring in `house/demo/props_sheet.png`); look at it when adding
  props.

### 5.6 Cloth and hair as secondary motion

[house] Nothing is keyed: `Actor._cloth` measures the hips' recent speed and turn rate and passes a lag, an
amplitude and a phase to the drawing code; skirts trail a walk or a turn and overshoot when the body stops;
shawls, braids, the pallu end and long hair use the same lag; a pendulum swings hanging props. [craft] Any
style benefits from the rule: loose things start late, arrive late, and overshoot.

---

## 6. Lip-sync

Principle [house, `house/voice.py`]: **the text decides which shapes the mouth makes; the audio decides when.**

- **Mouth model.** Four numbers per frame, drawn in every head view: jaw `open` (0..1), `wide` (−1 pursed …
  +1 spread), `teeth`, `press`. Named shapes (`VISEMES` in `house/rig.py`): closed, small, open, wide, O, aa,
  i, u, e, o, mbp (lips pressed), teeth (clenched: s, sh, ch, j).
- **Which.** `bn_visemes(text)` walks the Bengali script (conjuncts, vowel signs, inherent vowels, hasanta,
  numerals) into sounds: আ wide-open jaw, ই spread with teeth, উ small and pursed, এ half-open spread, ও round,
  অ open-mid; lips together for প ফ ব ভ ম; teeth for চ ছ জ ঝ স শ ষ; other consonants borrow lip shape and part
  of the jaw opening from the neighbouring vowels (coarticulation).
- **When.** `speech_segments(wav)` finds voiced stretches; words are dealt out over them with long pauses
  landing on punctuation; sounds are nudged onto loud, quiet or hissy parts; the jaw is scaled by loudness
  (silence = closed); lip closures always get at least one frame; **the mouth leads the sound by 40 ms**
  (`LIP_LEAD = 0.04`); the track is smoothed.
- **Fallbacks.** A line with no WAV yet gets the same shapes timed from the text alone (so picture work does
  not wait for voices); a line without text uses the amplitude envelope (`mouth_track`).
- **Who.** Narrators get no lip-sync by default (`ep.narrators`); when the narrator is on screen, sync by hand
  (`lips(actor, cue)` in an episode's `common.py`).
- **Debug.** `python -m house.voice lips voice/n01.wav "<text>"` prints units, segments and a per-frame bar.
- **Limits.** It "follows the text and the loudness of the take, it does not recognise phonemes… a take that
  departs from the text drifts until the next pause". This is one more reason the voice takes must match the
  script word for word (see `voice-pipeline.md`).

Another language [craft; only Bengali was built and tested]:

- Keep the 4-number mouth and the timing half; replace only text → sounds.
- Phonetic scripts (Hindi, Bengali, Japanese kana, Spanish, Indonesian…): a table from letters to
  vowel/consonant classes is enough. Japanese is the easy case: five vowels (a, i, u, e, o) map straight onto
  `aa, i, u, e, o`, plus `mbp` for ま/ば/ぱ rows and closed for ん.
- English and other irregular spellings: use a pronouncing dictionary or a grapheme-to-phoneme library, then
  map phonemes to the same shapes (bilabials → `mbp`; f/v → teeth on lip, use `teeth`; s/z/ch/j → `teeth`;
  w/oo → `u`; ah → `aa`; ee → `i`; oh → `o`).
- Limited-animation styles (anime-ish, paper cut-out) need only 3 shapes: closed, half, open, driven by the
  loudness envelope, with closures forced on silence. That is `mouth_track` alone.
- Whatever the method, check three things on a close-up: the mouth is closed in every silence, lips meet on
  m/b/p, and the mouth is never a frame late (late reads worse than early).

---

## 7. Consistency checks you run, and what the reviewer looks for

Sheets are cheap; a re-render of a 10-minute episode is not. Make these and **open them**.

### 7.1 Sheets

| Sheet | When | How | What to look for |
|---|---|---|---|
| **Cast lineup + height chart** | once per series; again per episode for that episode's cast | every spec standing on one ground line, **flat lighting** ([house] `make_lineup.py` draws with no renderer "so colours are the daylight albedo the specs define"), names underneath, horizontal lines at each age's head top | silhouettes distinct; heights in the right order; no two main colours the same; marks visible |
| **Silhouette row** [craft] | with the lineup | the same row filled black ([house] `spec.but(flat=(0,0,0))`) | can you name each one? |
| **Turnaround** | per new lead, per new costume layer or hair type | faces 0, 0.5, 1, 1.5, 2 (and the negative side for asymmetric designs) with guides | section 3.3 invariants |
| **Turn filmstrip** | when the rig's view code changes | 12–16 frames of one `face_to(2)` | pops: ear, hand, hair, depth order |
| **Expression sheet** | per lead | every emotion on that character's head, plus 3/4 for the ones used in dialogue | each emotion reads through cap, glasses, veil, moustache |
| **Pose sheet** | when poses are added | each new pose at faces 0, 0.5, 1, 2 | broken knees, hands inside bodies, twinning |
| **Hands and props** | when props are added | each hand pose palm and back; each prop held, with grip point marked | fingers close over the handle; grip vs point vs fist distinct |
| **Per-scene contact sheets** | every preview render | one frame every 1.5–3 s per scene with shot name and time burnt in ([house] `peek.py` before rendering, `sheets.py` from a rendered file) | see 7.3 |
| **Same character, three shots** | before the final render, for every lead | crop head-and-torso from three shots in different sets and light, scale to the same head height, put side by side | proportions, marks, costume layers, right variant in the right scene |

### 7.2 Colour-picker check

1. On the flat-lit lineup, sample the main garment, skin and accent of each character. They must equal the
   spec RGB exactly (allowing only anti-aliased edges). If not, something between spec and pixels is changing
   colour (a tint, a wrong variant, a leftover override).
2. In lit shots absolute values differ by design. Compare **relations**: the ratio between two characters'
   garment values under the same light, and hue order. A white sari must still be the lightest thing on its
   wearer in every shot; a "white" that turned bluish in moonlight (episode 5's handprints) is a lighting
   decision to make on purpose, not to discover.
3. Self-lit and flat characters skip step 2; check instead that they neither glow white (episode 1) nor
   vanish (episode 4's flat ghost was "faint" in two shots).

### 7.3 Reviewer checklist

Per character, on the model sheets:

- [ ] Recognisable in silhouette; distinct from every other cast member.
- [ ] Head-units and height match the age; placed correctly on the height chart.
- [ ] Colours equal the spec on the flat sheet.
- [ ] Guides hold across the turnaround: height, eye line, chin, shoulders, hem.
- [ ] Asymmetric details stay on their side through the whole turn; nothing pops.
- [ ] The distinguishing mark shows in front, 3/4 and profile; something stands in for it from behind.
- [ ] Every emotion used in the script reads on this character's face with its accessories.
- [ ] Hands: palm and back differ; held props sit in the grip.

Per episode, on the contact sheets:

- [ ] The same spec name is used for the character in every scene; variants appear only where the story says.
- [ ] Relative heights hold in every two-shot (a child is never as tall as an adult except by depth).
- [ ] The speaker's face is visible and lit in every shot that has dialogue; no prop, arm or subtitle covers
      the mouth or eyes.
- [ ] Nobody stands in the default pose for a whole shot; listeners look at speakers.
- [ ] No two characters hold the same pose or react on the same frame.
- [ ] Feet do not slide; seated characters are not bolt upright; turns pass through the 3/4 view.
- [ ] Lips are closed in silences and move only on that character's lines.
- [ ] Ghost or stylised characters read at the size and darkness of each shot they are in.
- [ ] Screen direction: a character who exits right enters the next shot from the left, and two people in
      conversation keep their sides across cuts [craft].

Across a series:

- [ ] Recurring roles reuse the base spec (and the same voice; see `voice-pipeline.md`).
- [ ] The lineup of the new episode is laid beside the previous episode's: same line weight, same eye style,
      same hand style, same palette logic.
- [ ] Old episodes still import after any kit change (smoke test), so their characters still draw the same.

---

## 8. Other styles, 3D, and AI-image/video routes

Sections 1–7 hold for every look; what changes is where the spec lives and what breaks first.
Everything in this section is [craft] unless marked; the production itself used only flat vector.

| Style | The spec is | Views | Watch for |
|---|---|---|---|
| **Flat vector** ([house]) | parameter record + drawing code | continuous angle | outline weight must scale with zoom consistently; far-limb shading; section 3.5 |
| **Paper cut-out** | a set of textured parts with pivot points, per view | usually 3–5 discrete drawings (front, 3/4, profile, back); cut between them on a fast frame or hide the swap behind a blink or a move | parts sliding off pivots; paper texture must stick to the part (not swim in screen space); drop-shadow offset constant; mirrored profile breaks asymmetries |
| **Ink / line, ink-wash** | proportions + line rules (weight, taper, where lines break) + wash palette | discrete or continuous | line weight consistent across shot sizes; "boil" the line with a seeded wobble held for 2–3 frames (animate on twos or threes) rather than per frame noise; wash bleed stays inside a mask tied to the part |
| **Chibi** | 2–3 heads tall; the face is the character | front and 3/4 carry almost everything | hands and feet are tiny, so emotion needs big head tilts, whole-body squash and props; keep eye size and spacing exact, they are the identity |
| **Anime-ish** | head construction + eye design (iris shape, highlight positions, lash lines) + hair as named chunks | 5 views, strong 3/4 | highlights in the eyes keep the same side in every shot; hair chunks each lag separately; limited animation is part of the look: holds, blinks, 3-shape mouth flaps, one moving element per shot |
| **Realistic-proportion 2D** | 7–8 heads, real joint limits | 8 views, more in-betweens | foreshortening errors are obvious; a turntable of flat parts will not hold up; consider a 3D base (below) rendered flat |
| **Silhouette / shadow puppet** | outline only, profile-first, joints as visible pins | profile and its mirror are legitimate here | all expression is pose, head angle and timing; cut-out eyes; hands must be shapes (spread, point, fist); [house] `flat=` characters and `shadowplay.py` are this style inside the house look |

**3D route** (model + rig, rendered toon or realistic). Consistency of form is free: one model. You still need:
the same sheets rendered from the model (turnaround, expression shape keys, pose library, hand poses); a fixed
shader ramp and outline setting per character stored with the asset, not per shot; a fixed lens range per
shot size (a wide lens up close changes a face as much as a redesign); the same named-variant discipline for
costumes; and the planted-feet and acting rules above, which are style-independent.

**AI image / AI video route.** Nothing is consistent by construction, so the model sheet does the work the
rig did. (Planning notes from our own playbook are marked [notes].)

1. Make and approve a **reference sheet** first: front, 3/4 and profile, neutral pose, flat even light, plain
   background, full body plus a head close-up [notes: "Character reference sheet … (front, 3/4 and profile,
   well lit)"]. Add an expression strip and the costume variants. This sheet is the character.
2. Write a **fixed descriptor block** per character (age, build, face shape, hair, each garment with its
   colour, the distinguishing mark) and paste it verbatim into every prompt. Change only the action and the
   shot. Rewording the description is redesigning the character.
3. Use the tool's identity features (character/ingredient references, image-to-video from an approved still,
   fixed seeds where the tool honours them). [notes] "Make … keyframe stills first, then Frames-to-Video with
   first+last frames. Chain the last frame of one clip into the next."
4. **Approve a still per shot before animating it** [notes: this "is what keeps retries near 2"]. Budget by
   clips, not cuts [notes: "Count clips, not cuts"].
5. Run the same checks: the "same character, three shots" strip is the main one; also height against other
   characters, the mark, garment colours sampled against the sheet. Reject and regenerate on drift; do not
   fix identity in the edit.
6. Keep designs simple and flat-coloured: fewer details means fewer things that can drift. Avoid text and
   fine patterns on clothes.
7. Lip-sync and exact word timing are weak on this route; plan narration over picture, or dialogue shots
   short and few. The voice pipeline and its word gate are unchanged.

---

## 9. Known weak spots of the house rig (so you do not rediscover them)

From `house/README.md` ("Known weak spots") and the episode reports:

- "The rig is a turntable of flat parts, not a 3-D model: cross-legged sitting in pure profile is approximate,
  an ear or a hand can flip sides at one angle during a turn, the back of a `fist` and of a `grip` look alike,
  and a face seen from 3/4 behind is only hair. Check unusual poses in the view you need."
- "A skirt is a convex hull that sways and trails: no ripples, no wind, no separate front and back panel; a
  sari in a wide profile stride is pulled in rather than draped."
- Sleepers in `lie_quilt` report their standing head point; frame close-ups from the mat (ep08
  `common.py`, `sleeper_head`).
- A smile in 3/4 view can read as an open-mouthed, eerie grin (episode 3); check smiling close-ups in the
  view used.
- Kneel and squat and people seated on benches had "odd knees" in some views (episode 4).
- Top-down insert hands are simple, mitten-like shapes (episodes 1, 4).
- An arm raised to a phone or a held object can hide the mouth (episode 6, 8).
- A flat cut-out ghost is faint on dark backgrounds (episode 4); a self-lit one is too bright without the
  ep02 dimming (episode 1).
