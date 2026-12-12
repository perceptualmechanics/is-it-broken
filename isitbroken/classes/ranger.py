"""Ranger (SRD 5.2), Hunter. Longbow with the Archery style, Hunter's Mark, Colossus Slayer."""
from ..engine import Class


class Ranger(Class):
    name = 'Ranger'
    role = 'striker'
    hit_die = 10
    con = 2
    ranged = True
    armor = {1: 16, 5: 17}      # studded leather or a breastplate, + Dex
    caster = 'half'
    POLICY = ('Hunter\'s Mark (its free casts first, then its lowest slot) in rounds 1-2 of every fight; Colossus Slayer once a turn. '
              'Superior Hunter\'s Prey (11th), Relentless Hunter (13th), Precise Hunter (17th), Foe Slayer (20th).')

    def long_rest(self, pc): pc.hm = 2 if pc.L < 5 else 3 if pc.L < 9 else 4 if pc.L < 13 else 5 if pc.L < 17 else 6

    def turn(self, pc, f):
        if pc.conc != 'mark' and f.round <= 2:
            if pc.hm > 0: pc.hm -= 1; f.concentrate(pc, 'mark')
            elif sum(pc.slots) > 0 and pc.slot(1): f.concentrate(pc, 'mark')
        pc.cs = pc.prey = False
        for _ in range(2 if f.L >= 5 else 1):
            m = f.target()
            if not m: return
            mark = pc.conc == 'mark'
            h = f.attack(pc, m, pc.P + pc.M + pc.I + 2, adv=1 if (f.L >= 17 and mark) else 0)
            if not h: continue
            dmg = f.d(h, 8) + pc.M + pc.I + (f.d(h, 10 if f.L >= 20 else 6) if mark else 0)
            if f.L >= 3 and not pc.cs: pc.cs = True; dmg += f.d(h, 8)   # Colossus Slayer
            f.hit(pc, m, dmg)
            if f.L >= 11 and mark and not pc.prey:   # Superior Hunter's Prey: the mark's die on a second creature
                others = [x for x in f.awake() if x is not m]
                if others: pc.prey = True; f.hit(pc, others[0], f.d(1, 10 if f.L >= 20 else 6))

    def keeps_concentration(self, pc, f): return pc.L >= 13 and pc.conc == 'mark'   # Relentless Hunter


CLASS = Ranger
