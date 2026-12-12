"""Barbarian (SRD 5.2), Path of the Berserker. A greatsword, Rage, Reckless Attack."""
from ..engine import Class


def rage_damage(L): return 2 if L < 9 else 3 if L < 16 else 4


class Barbarian(Class):
    name = 'Barbarian'
    role = 'front'
    hit_die = 12
    con = 3
    armor = {1: 15, 20: 17}     # Unarmored Defense: 10 + Dex 2 + Con (Primal Champion at 20th)
    magic_armor = False
    con_save_proficient = True
    POLICY = ('Rages in every fight while uses last (one back on a Short Rest); Reckless Attack every turn from 2nd; Brutal Strike on the first '
              'attack from 9th. Berserker: Frenzy (3rd), Retaliation (10th), Intimidating Presence once a Long Rest (14th). '
              'Assumes every monster deals Bludgeoning, Piercing or Slashing damage (Rage halves all of it).')

    def setup(self, pc):
        if pc.L >= 20:   # Primal Champion: Strength and Constitution +4
            pc.con += 2; pc.con_save += 2; pc.body.max += 2 * pc.L; pc.body.hp = pc.body.max
        pc.str = pc.M + (2 if pc.L >= 20 else 0)

    def long_rest(self, pc):
        pc.rmax = 2 if pc.L < 3 else 3 if pc.L < 6 else 4 if pc.L < 12 else 5 if pc.L < 17 else 6
        pc.rage = pc.rmax; pc.persist = 1; pc.ip = 1
    def short_rest(self, pc): pc.rage = min(pc.rmax, pc.rage + 1); pc.relentless = 10

    def fight_start(self, pc, f):
        pc.raging = False; pc.reck = False
        if pc.rage == 0 and pc.L >= 15 and pc.persist: pc.persist = 0; pc.rage = pc.rmax   # Persistent Rage

    def turn(self, pc, f):
        if not pc.raging and pc.rage > 0: pc.rage -= 1; pc.raging = True   # Rage (a Bonus Action)
        elif pc.L >= 14 and pc.ip and pc.raging:   # Intimidating Presence (a Bonus Action)
            pc.ip = 0; dc = 8 + pc.P + pc.str
            for m in f.enemies():
                if not f.save(m, dc): m['fright'] = f.round + 9; m['fright_dc'] = dc   # a minute, with a save at the end of each turn
        pc.reck = pc.L >= 2
        first = True
        for i in range(2 if f.L >= 5 else 1):
            m = f.target()
            if not m: return
            brutal = pc.L >= 9 and pc.reck and i == 0   # one attack roll a turn, hit or miss
            h = f.attack(pc, m, pc.P + pc.str + pc.I, adv=1 if pc.reck else 0, flat=brutal)
            if not h: continue
            dmg = f.d(2 * h, 6) + pc.str + pc.I + (rage_damage(pc.L) if pc.raging else 0)
            if brutal: dmg += f.d((2 if pc.L >= 17 else 1) * h, 10)
            if first and pc.L >= 3 and pc.reck and pc.raging: dmg += f.d(rage_damage(pc.L) * h, 6)   # Frenzy
            first = False
            f.hit(pc, m, dmg)

    def monster_attacking(self, pc, f, a):
        if pc.reck: a.adv = 0 if a.adv < 0 else 1   # Reckless Attack: attacks against it have Advantage

    def take_damage(self, pc, f, dmg):
        if pc.raging: dmg /= 2
        if pc.L >= 10 and not pc.react and pc.body.hp > dmg:   # Retaliation: a melee attack back (a Reaction)
            pc.react = True; m = f.target()
            if m:
                h = f.attack(pc, m, pc.P + pc.str + pc.I)
                if h: f.hit(pc, m, f.d(2 * h, 6) + pc.str + pc.I + (rage_damage(pc.L) if pc.raging else 0))
        return dmg

    def at_zero(self, pc, f):
        if pc.L >= 11 and pc.raging:   # Relentless Rage
            ok = f.r20() + pc.con_save >= pc.relentless; pc.relentless += 5
            if ok: pc.body.hp = 2 * pc.L; return True
        return False


CLASS = Barbarian
