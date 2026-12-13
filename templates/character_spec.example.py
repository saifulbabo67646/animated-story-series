"""A generic character spec: the single source of truth for how a character looks.

Copy this into your kit (for example <kit>/rig.py + <kit>/cast.py) and adapt the fields to your style.
The idea, from the kit that made the series (house/rig.py `CharacterSpec`, house/cast.py):

  * A character is DATA (this record), never drawing code. The drawing code reads the record, so the same
    character comes out identical in every shot and every episode.
  * Proportions are derived from a few numbers (age preset, height, build), never typed per shot.
  * Colours are exact RGB "daylight" values. Night, lamp light and grades are applied by the renderer.
  * A costume change or an older self is a NAMED VARIANT made with .but(), so it cannot drift.
  * `seed` drives every per-character random choice (hair strands, blink phase, idle phase).

Run it:  python character_spec.example.py     -> prints the cast's height chart and runs the checks.
Nothing here depends on a drawing library. See references/character-consistency.md for the method.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

RGB = tuple  # (r, g, b), 0-255, daylight albedo

# ---------------------------------------------------------------------------------------------------------
# 1. Proportion presets. Height is in world units (here the frame is 1280x720 units at zoom 1);
#    `heads` = how many head-heights tall the figure is. These five rows are the house kit's values, a
#    cartoon scale with big heads (natural proportions would be about 6 heads for a child and 7.5 for an
#    adult). Change the table for your style, then never change it again inside a series.
# ---------------------------------------------------------------------------------------------------------
AGES = {
    #          height  heads  shoulder half-width (x height)  hip half-width  limb thickness
    'tot':   dict(height=172, heads=2.95, sh=0.118, hip=0.092, thick=1.22),   # about 7 years
    'child': dict(height=214, heads=3.25, sh=0.116, hip=0.088, thick=1.12),   # about 11
    'teen':  dict(height=256, heads=3.60, sh=0.114, hip=0.086, thick=1.02),   # about 14
    'adult': dict(height=300, heads=3.95, sh=0.118, hip=0.090, thick=1.00),
    'elder': dict(height=280, heads=3.80, sh=0.114, hip=0.092, thick=1.00),   # shorter, and posed leaning
}

# Named skin tones: every character picks one by name, so two characters of one family match exactly.
SKIN = {'fair': (236, 186, 142), 'wheat': (224, 170, 124), 'brown': (198, 142, 100), 'dark': (160, 108, 74)}


@dataclass(frozen=True)
class CharacterSpec:
    # --- identity ---------------------------------------------------------------------------------------
    name: str                              # registry key; also the speaker id in lines.json when they speak
    role: str = ''                         # one line: who they are in the story
    # --- proportions ------------------------------------------------------------------------------------
    age: str = 'adult'                     # key of AGES
    height: float | None = None            # override the preset (a small 10-year-old: 200)
    build: float = 1.0                     # body width factor: 0.8 thin ... 1.25 stout
    limb: float = 1.0                      # limb length factor (a long-armed spirit: 1.35)
    head: float = 1.0                      # head size factor
    # --- shape language (what the silhouette says before any detail) --------------------------------------
    shape: str = 'round'                   # round = friendly, square = solid, triangle = sharp, long = uncanny
    silhouette_hook: str = ''              # the ONE thing that identifies them in black: 'two pigtails',
                                           # 'bun + shawl', 'tuft and staff'. Must differ within a cast.
    # --- palette: exact colours, at most 3 large areas + 1 accent -----------------------------------------
    skin: str | RGB = 'wheat'
    hair: str = 'short'                    # a hairstyle your head drawing knows
    hair_col: RGB = (34, 24, 24)
    top: str = 'shirt'                     # garment types your body drawing knows
    top_col: RGB = (198, 152, 62)
    bottom: str = 'trousers'
    bottom_col: RGB = (70, 78, 110)
    accent_col: RGB | None = None          # border, trim, ribbon: the small saturated note
    # --- costume layers, innermost first (drawn in this order, with depth sorting per view) ---------------
    layers: tuple = ()                     # e.g. ('shawl', 'veil'); each has a rule for every view
    layer_cols: tuple = ()                 # one colour per layer
    feet: str = 'bare'
    # --- distinguishing marks (survive every view and every light) ----------------------------------------
    marks: tuple = ()                      # 'glasses', 'moustache', 'beard', 'mole_left_cheek' ...
                                           # one-sided marks must name their side and stay on it
    # --- face ---------------------------------------------------------------------------------------------
    eyes: str = 'normal'                   # normal | hollow | glow | none
    brow: float = 0.0                      # resting brow: -1 worried ... +1 stern (the neutral face is a choice)
    default_emotion: str = 'neutral'
    # --- special rendering --------------------------------------------------------------------------------
    flat: RGB | None = None                # draw as a flat silhouette of this colour (shadow figures)
    self_light: RGB | None = None          # own light, independent of scene lamps (spirits); keep it dim
    alpha: float = 1.0
    # --- behaviour defaults the actor system reads ----------------------------------------------------------
    posture: str = 'upright'               # upright | lean (elders) | slouch | stiff
    tempo: float = 1.0                     # how fast they move and gesture: 0.8 slow elder ... 1.2 quick child
    seed: int = 0                          # unique per character

    def but(self, **changes) -> 'CharacterSpec':
        """A named variant: the same character with a few fields changed. Nothing else can drift."""
        return replace(self, **changes)

    # derived, never typed by hand
    @property
    def H(self) -> float:
        return self.height or AGES[self.age]['height']

    @property
    def head_h(self) -> float:
        return self.H / AGES[self.age]['heads'] * self.head

    @property
    def skin_rgb(self) -> RGB:
        return SKIN[self.skin] if isinstance(self.skin, str) else self.skin

    def palette(self) -> dict:
        p = {'skin': self.skin_rgb, 'hair': self.hair_col, 'top': self.top_col, 'bottom': self.bottom_col}
        if self.accent_col:
            p['accent'] = self.accent_col
        p.update({name: col for name, col in zip(self.layers, self.layer_cols)})
        return p


# ---------------------------------------------------------------------------------------------------------
# 2. The written design spec goes next to the data, as the comment above each character:
#    who they are, the three adjectives, the silhouette hook, what must never change.
# ---------------------------------------------------------------------------------------------------------

# MIRA, 10. Quick, stubborn, kind. Round shapes; two pigtails with red ribbons (the hook); rust frock with a
# cream trim. Never without the ribbons. Smaller than the preset child: she looks up at everyone.
mira = CharacterSpec('mira', role='the child lead', age='child', height=200, shape='round',
                     silhouette_hook='two pigtails with ribbons', skin='wheat', hair='pigtails',
                     top='frock', top_col=(204, 112, 70), bottom='skirt', bottom_col=(204, 112, 70),
                     accent_col=(250, 236, 210), marks=('ribbons',), feet='sandal', tempo=1.2, seed=42)

# GRANDMOTHER, 70. Frail, dry, iron underneath. Long soft triangle: bun, white sari with a green border,
# shawl; leans forward. Glasses always. The border colour is her signature and never changes.
grandmother = CharacterSpec('grandmother', role='the elder who gives the rule', age='elder', shape='triangle',
                            silhouette_hook='bun + shawl, leaning', skin='wheat', hair='bun',
                            hair_col=(226, 224, 218), top='blouse', top_col=(236, 232, 224), bottom='sari',
                            bottom_col=(236, 232, 224), accent_col=(40, 92, 70), layers=('shawl',),
                            layer_cols=((150, 140, 120),), marks=('glasses',), posture='lean', tempo=0.8,
                            brow=0.3, seed=43)

# FATHER, 38. Calm, amused, later shaken. Square shapes; blue-grey kurta and brown lungi, beard and moustache.
father = CharacterSpec('father', role='the rationalist parent', age='adult', shape='square',
                       silhouette_hook='beard + shawl over one shoulder', skin='brown', hair='side_part',
                       top='kurta', top_col=(96, 128, 140), bottom='lungi', bottom_col=(110, 70, 60),
                       layers=('shawl',), layer_cols=((128, 94, 66),), marks=('beard', 'moustache'),
                       feet='sandal', seed=41)

# THE TALL ONE. Not a person with a face: a long flat silhouette, taller than any adult, small head, arms
# too long. Drawn in one colour so it reads as a shape, and its menace comes from proportion alone.
tall_one = CharacterSpec('tall_one', role='the thing on the road', age='adult', height=360, build=0.62,
                         limb=1.35, head=0.8, shape='long', silhouette_hook='too tall, arms past the knees',
                         hair='wet', top='bare', bottom='trousers', flat=(8, 10, 16), eyes='none', seed=45)

# Variants: same person, named differences.
father_market = father.but(marks=('beard', 'moustache', 'cap'))                       # a cap for the market
father_old = father.but(name='father_old', age='elder', hair='bald', hair_col=(206, 204, 196),
                        marks=('beard', 'moustache', 'cap', 'glasses'), posture='lean', seed=46)   # 30 years on
grandmother_in_bed = grandmother.but(layers=(), layer_cols=())                        # no shawl indoors

CAST = {c.name: c for c in (mira, grandmother, father, tall_one, father_old)}
VARIANTS = dict(father_market=father_market, grandmother_in_bed=grandmother_in_bed)


# ---------------------------------------------------------------------------------------------------------
# 3. Checks you can run before drawing anything. The thresholds are recommendations, not measurements.
# ---------------------------------------------------------------------------------------------------------
def colour_distance(a: RGB, b: RGB) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def check_cast(cast: dict, min_top_distance: float = 40.0, min_height_step: float = 8.0) -> list:
    problems = []
    people = [c for c in cast.values() if c.flat is None]
    seeds = [c.seed for c in cast.values()]
    if len(set(seeds)) != len(seeds):
        problems.append('two characters share a seed: their blinks and idle motion will be in step')
    hooks = {}
    for c in cast.values():
        if not c.silhouette_hook:
            problems.append(f'{c.name}: no silhouette hook')
        other = hooks.setdefault(c.silhouette_hook, c)
        if other is not c and other.name.split('_')[0] != c.name.split('_')[0]:
            problems.append(f'{other.name} and {c.name} share a silhouette hook')
    for i, a in enumerate(people):
        for b in people[i + 1:]:
            if a.name.split('_')[0] == b.name.split('_')[0]:
                continue                                   # the same person at another age
            if colour_distance(a.top_col, b.top_col) < min_top_distance:
                problems.append(f'{a.name} and {b.name}: top colours too close to tell apart in a wide shot')
            if a.age == b.age and abs(a.H - b.H) < min_height_step and a.shape == b.shape:
                problems.append(f'{a.name} and {b.name}: same age, height and shape; change one')
    for c in cast.values():
        if len(c.layers) != len(c.layer_cols):
            problems.append(f'{c.name}: layers and layer_cols differ in length')
    return problems


def height_chart(cast: dict) -> str:
    rows = sorted(cast.values(), key=lambda c: -c.H)
    tallest = rows[0].H
    out = []
    for c in rows:
        bar = '#' * round(40 * c.H / tallest)
        out.append(f'{c.name:<14}{c.H:>5.0f} units  {c.H / c.head_h:4.2f} heads  {bar}')
    return '\n'.join(out)


if __name__ == '__main__':
    print(height_chart(CAST))
    issues = check_cast(CAST)
    print('\n'.join('PROBLEM: ' + p for p in issues) if issues else 'cast checks passed')
    raise SystemExit(1 if issues else 0)
