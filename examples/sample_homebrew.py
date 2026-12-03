"""A neutral sample homebrew class, the Spellblade: a half caster who fights with a sword and burns spell slots into it.

    python3 -m isitbroken examples/sample_homebrew.py
"""
from isitbroken import Class


class Spellblade(Class):
    name = 'Spellblade'
    role = 'front'
    hit_die = 10
    con = 2
    armor = {1: 16, 5: 17}      # a breastplate or half plate, + Dex, no shield (a hand free for spells)
    con_save_proficient = True
    caster = 'half'
    POLICY = ('A longsword in two hands (1d10). Edge Ward: in round 1 of each fight, while it has a slot, it spends its lowest slot for '
              'Temporary Hit Points (5 x the slot level + its Proficiency Bonus). Runed Edge: from 3rd, its first hit each turn deals '
              '1d6 Force more (2d6 at 11th). Extra Attack at 5th. Mirror Step (7th): once a Short Rest, a Reaction that turns a hit.')

    def short_rest(self, pc): pc.step = pc.L >= 7

    def turn(self, pc, f):
        if f.round == 1 and sum(pc.slots) > 0:   # Edge Ward (a Bonus Action)
            lvl = pc.slot(1); pc.body.temp = max(pc.body.temp, 5 * lvl + pc.P)
        first = True
        for _ in range(2 if f.L >= 5 else 1):
            m = f.target()
            if not m: return
            h = f.attack(pc, m, pc.P + pc.M + pc.I)
            if not h: continue
            dmg = f.d(h, 10) + pc.M + pc.I
            if first and f.L >= 3: dmg += f.d(h * (2 if f.L >= 11 else 1), 6); first = False   # Runed Edge
            f.hit(pc, m, dmg)

    def defend(self, pc, f, a):
        if pc.step and not pc.react: pc.step = False; pc.react = True; a.hit = False   # Mirror Step


CLASS = Spellblade
