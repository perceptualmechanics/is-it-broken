"""Rogue (SRD 5.2), Thief. A rapier, Steady Aim for Advantage, Sneak Attack."""
from ..engine import Class


class Rogue(Class):
    name = 'Rogue'
    role = 'striker'
    hit_die = 8
    con = 2
    armor = {1: 15, 4: 16, 8: 17}   # studded leather (12) + Dexterity
    POLICY = ('Sneak Attack on every hit, with an ally beside the target; Steady Aim every turn for Advantage from 3rd; '
              'Uncanny Dodge on the first hit each round from 5th.')

    def turn(self, pc, f):
        m = f.target()
        if not m: return
        h = f.attack(pc, m, pc.P + pc.M + pc.I, adv=1 if f.L >= 3 else 0)   # Steady Aim
        if h: f.hit(pc, m, f.d(h, 8) + pc.M + pc.I + f.d(h * ((f.L + 1) // 2), 6))   # Sneak Attack

    def take_damage(self, pc, f, dmg):
        if f.L >= 5 and not pc.react: pc.react = True; return dmg / 2   # Uncanny Dodge
        return dmg


CLASS = Rogue
