"""Warlock (SRD 5.2), Fiend Patron. Eldritch Blast with Agonizing Blast, Hex, Fireball, Mystic Arcanum."""
from ..engine import Class


class Warlock(Class):
    name = 'Warlock'
    role = 'support'
    hit_die = 8
    con = 2
    armor = 14                  # studded leather (12) + Dex 2
    caster = 'pact'
    POLICY = ('Fireball with a Pact slot in round 1 when two or more creatures stand (5th+); Hex with a Pact slot otherwise, keeping a slot '
              'for each later fight before a rest; Eldritch Blast every turn. Mystic Arcanum once each a Long Rest; Hurl Through Hell (14th) '
              'once a Long Rest. Dark One\'s Blessing on each kill.')

    def long_rest(self, pc): pc.arcana = {6, 7, 9}; pc.htth = 1

    def blast(self, pc, f):
        for _ in range(1 if f.L < 5 else 2 if f.L < 11 else 3 if f.L < 17 else 4):
            m = f.target()
            if not m: return
            h = f.attack(pc, m, pc.spell_atk)
            if h: self.dmg(pc, f, m, f.d(h, 10) + (pc.M if f.L >= 2 else 0) + (f.d(h, 6) if pc.conc == 'hex' else 0))

    def dmg(self, pc, f, m, x):
        was = m['hp'] > 0
        f.hit(pc, m, x)
        if was and m['hp'] <= 0: pc.body.temp = max(pc.body.temp, pc.M + f.L)   # Dark One's Blessing

    def turn(self, pc, f):
        ms = f.enemies()
        spare = pc.pact - (f.fights_left - 1)   # keep a slot for each later fight before the next rest
        if f.L >= 17 and 9 in pc.arcana and f.round >= 2 and any(m['hp'] <= 100 for m in ms):   # Power Word Kill
            pc.arcana.discard(9); m = max([m for m in ms if m['hp'] <= 100], key=lambda x: x['hp']); self.dmg(pc, f, m, m['hp']); return
        if f.L >= 11 and 6 in pc.arcana and len(ms) >= 3 and f.round == 1:   # Circle of Death
            pc.arcana.discard(6); x = f.d(8, 6)
            for m in ms[:3]: self.dmg(pc, f, m, x // 2 if f.save(m, pc.dc) else x)
            return
        if f.L >= 13 and 7 in pc.arcana and f.round == 1:   # Finger of Death
            pc.arcana.discard(7); m = max(ms, key=lambda x: x['hp']); x = f.d(7, 8) + 30; self.dmg(pc, f, m, x // 2 if f.save(m, pc.dc) else x); return
        if f.L >= 5 and len(ms) >= 2 and f.round == 1 and pc.pact > 0 and spare > 0:   # Fireball
            pc.pact -= 1; x = f.d(8 + pc.pact_lv - 3, 6)
            for m in sorted(ms, key=lambda x: x['hp'])[:f.k_targets(2.5)]: self.dmg(pc, f, m, x // 2 if f.save(m, pc.dc) else x)
            return
        if pc.conc != 'hex' and pc.pact > 0 and spare > 0: pc.pact -= 1; f.concentrate(pc, 'hex')   # Hex (a Bonus Action)
        if f.L >= 14 and pc.htth:   # Hurl Through Hell
            m = f.target(); h = f.attack(pc, m, pc.spell_atk) if m else 0
            if h:
                pc.htth = 0; self.dmg(pc, f, m, f.d(h, 10) + pc.M + (f.d(h, 6) if pc.conc == 'hex' else 0))
                if m['hp'] > 0 and not f.save(m, pc.dc): self.dmg(pc, f, m, f.d(8, 10)); m['stun'] = f.round + 1   # gone until the end of its next turn
                for _ in range(1 if f.L < 17 else 2):
                    mm = f.target()
                    if mm:
                        hh = f.attack(pc, mm, pc.spell_atk)
                        if hh: self.dmg(pc, f, mm, f.d(hh, 10) + pc.M + (f.d(hh, 6) if pc.conc == 'hex' else 0))
                return
        self.blast(pc, f)


CLASS = Warlock
