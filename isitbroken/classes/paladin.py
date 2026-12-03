"""Paladin (SRD 5.2), Oath of Devotion. Longsword and shield with the Dueling style."""
from ..engine import Class


class Paladin(Class):
    name = 'Paladin'
    role = 'front'
    hit_die = 10
    con = 2
    armor = {1: 18, 5: 20}      # chain mail and shield, then plate and shield
    caster = 'half'
    revivify = True
    POLICY = ('Divine Smite (a Bonus Action, once a turn) with its highest slot on a Critical Hit or in rounds 1-2; '
              'Lay on Hands (a Bonus Action) to pick up a fallen ally.')

    def long_rest(self, pc): pc.loh = 5 * pc.L

    def turn(self, pc, f):
        ba = False
        down = f.downed()
        if down and pc.loh > 0: g = min(pc.loh, 10 + f.L); pc.loh -= g; f.heal(pc, down[0], g); ba = True
        for _ in range(2 if f.L >= 5 else 1):
            m = f.target()
            if not m: return
            h = f.attack(pc, m, pc.P + pc.M + pc.I)
            if h:
                dmg = f.d(h, 8) + pc.M + 2 + pc.I + (f.d(h, 8) if f.L >= 11 else 0)   # Radiant Strikes from 11th
                if not ba and f.L >= 2 and sum(pc.slots) > 0 and (h == 2 or f.round <= 2):
                    lvl = pc.top_slot(1); dmg += f.d((1 + lvl) * h, 8); ba = True   # Divine Smite
                f.hit(pc, m, dmg)


CLASS = Paladin
