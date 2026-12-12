"""Monk (SRD 5.2), Warrior of the Open Hand. Martial Arts, Flurry of Blows, Stunning Strike, Deflect Attacks."""
from ..engine import Class


def ma_die(L): return 12 if L >= 17 else 10 if L >= 11 else 8 if L >= 5 else 6


class Monk(Class):
    name = 'Monk'
    role = 'striker'
    hit_die = 8
    con = 2
    armor = {1: 15, 4: 16, 8: 17, 12: 18, 20: 22}   # Unarmored Defense: 10 + Dex + Wis (Wisdom 14, 16 at 12th; Body and Mind's +4 to each at 20th)
    magic_armor = False
    POLICY = ('Flurry of Blows every turn and Stunning Strike (5th+) on its first hit each turn against a creature not already Stunned, while '
              'its Focus Points last, keeping half its points for the second fight before each Short Rest. Deflect Attacks (3rd) on the first '
              'hit each round; Wholeness of Body (6th) below 40% of its Hit Points; Perfect Focus (15th); Superior Defense in round 1 (18th); '
              'Quivering Palm once a fight (17th).')

    def setup(self, pc):
        pc.wis = 5 if pc.L >= 20 else 3 if pc.L >= 12 else 2
        if pc.L >= 20: pc.M += 2   # Body and Mind: Dexterity 24
        pc.kdc = 8 + pc.P + pc.wis
    def long_rest(self, pc): pc.whole = pc.wis
    def short_rest(self, pc): pc.fp = pc.L if pc.L >= 2 else 0

    def fight_start(self, pc, f):
        if pc.L >= 15 and pc.fp < 4: pc.fp = 4   # Perfect Focus
        pc.superior = False; pc.palm = False

    def spare(self, pc, f, cost):
        keep = (f.fights_left - 1) * (pc.L // 2)   # Focus Points kept for the later fights before the next rest
        return pc.fp - cost >= keep

    def strike(self, pc, f, stun_ok):
        m = f.target()
        if not m: return False
        h = f.attack(pc, m, pc.P + pc.M + pc.I)
        if not h: return stun_ok
        f.hit(pc, m, f.d(h, ma_die(pc.L)) + pc.M + pc.I)
        if m['hp'] > 0 and pc.L >= 17 and not pc.palm and pc.fp >= 4 and m['hp'] > 60:   # Quivering Palm
            pc.palm = True; pc.fp -= 4; x = f.d(10, 12); f.hit(pc, m, x // 2 if f.save(m, pc.kdc) else x)
        if stun_ok and m['hp'] > 0 and pc.L >= 5 and m.get('stun', -9) < f.round and self.spare(pc, f, 1):   # Stunning Strike
            pc.fp -= 1
            if not f.save(m, pc.kdc): m['stun'] = f.round
            return False
        return stun_ok

    def turn(self, pc, f):
        b = pc.body
        if pc.L >= 18 and f.round == 1 and not pc.superior and self.spare(pc, f, 3): pc.fp -= 3; pc.superior = True   # Superior Defense
        if pc.L >= 6 and pc.whole and b.hp < b.max * 0.4:   # Wholeness of Body (a Bonus Action)
            pc.whole -= 1; f.heal(pc, pc, f.d(1, ma_die(pc.L)) + pc.wis); n = 0
        elif pc.L >= 2 and self.spare(pc, f, 1): pc.fp -= 1; n = 3 if pc.L >= 10 else 2   # Flurry of Blows
        else: n = 1   # Martial Arts' Bonus Action strike
        stun_ok = True
        for _ in range((2 if pc.L >= 5 else 1) + n): stun_ok = self.strike(pc, f, stun_ok)

    def take_damage(self, pc, f, dmg):
        if pc.superior: dmg /= 2
        if pc.L >= 3 and not pc.react: pc.react = True; dmg = max(0, dmg - (f.d(1, 10) + pc.M + pc.L))   # Deflect Attacks
        return dmg


CLASS = Monk
