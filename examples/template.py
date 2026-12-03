"""TEMPLATE: copy this file, rename the class, and fill it in. Then run:

    python3 -m isitbroken path/to/your_class.py

A class file is plain Python. It defines one Class subclass and names it CLASS at the bottom. Every number and every
method below is optional except `turn`; leave one out and the default (shown) applies. TEMPLATE.md lists everything a
class can read and call during a fight.

The character (`pc`) arrives built: pc.L (level), pc.P (Proficiency Bonus), pc.M (main ability modifier: +3, +4 at 4th,
+5 at 8th), pc.I (magic weapon or focus bonus: +1 at 8th, +2 at 14th, +3 at 18th), pc.spell_atk, pc.dc, pc.body (hp,
max, ac, temp), pc.slots (spell slots by level, if a caster). Keep your own resources on `pc` (pc.ki, pc.uses, ...).
"""
from isitbroken import Class


class MyClass(Class):
    name = 'My Class'
    role = 'striker'            # front | healer | striker | support | caster: where it stands, so how often monsters pick it
    hit_die = 8                 # d6, d8, d10 or d12
    con = 2                     # Constitution modifier
    armor = 14                  # AC before magic armor; or by level, e.g. {1: 16, 5: 17}
    magic_armor = True          # +1 AC at 8th and +2 at 14th from magic armor
    con_save_proficient = False # for Concentration saves
    caster = None               # None, 'full', 'half' or 'pact' (spell slots on pc.slots, or pc.pact / pc.pact_lv)
    revivify = False            # casts Revivify on a dead ally between fights (5th+, with a 3rd-level slot)
    # In plain words, when the class spends its resources. Every report quotes it, so the verdict says how it was played.
    POLICY = 'Describe when it spends its uses, slots and Reactions.'

    def long_rest(self, pc):
        pc.uses = pc.P          # resources that come back on a Long Rest

    def short_rest(self, pc):
        pass                    # resources that come back on a Short Rest (this also runs inside every Long Rest)

    def turn(self, pc, f):
        """Its turn: action, Bonus Action and any extra attacks. f is the fight (TEMPLATE.md)."""
        m = f.target()          # the awake monster with the fewest Hit Points
        if not m: return
        h = f.attack(pc, m, pc.P + pc.M + pc.I)          # 0 miss, 1 hit, 2 Critical Hit
        if h: f.hit(pc, m, f.d(h, 8) + pc.M + pc.I)       # roll the dice once per hit, twice on a Critical Hit (h)

    # Optional moments (delete what you don't use):
    # def take_damage(self, pc, f, dmg): return dmg     # Resistance, damage reduction
    # def defend(self, pc, f, a): ...                    # a Reaction against a hit: set a.hit = False (a.roll, a.ac, a.m['atk'])
    # def at_zero(self, pc, f): return False             # keep it up at 0 Hit Points (set pc.body.hp yourself)


CLASS = MyClass
