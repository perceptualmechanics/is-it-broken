"""Bard (SRD 5.2), College of Lore. Healing Word, Bardic Inspiration, control spells, Vicious Mockery."""
from ..engine import Class, cantrip_dice
from ._spells import area_spell, hypnotic_pattern


def bi_die(L): return 12 if L >= 15 else 10 if L >= 10 else 8 if L >= 5 else 6


class Bard(Class):
    name = 'Bard'
    role = 'support'
    hit_die = 8
    con = 2
    armor = 14                  # studded leather (12) + Dex 2
    caster = 'full'
    POLICY = ('Healing Word (Bonus Action) on a fallen ally, and then no other slot that turn (one spell slot a turn); otherwise a Bardic Inspiration die to a companion, spent to turn a miss. In rounds 1-3, '
              'a control spell if none holds (Faerie Fire below 5th, Hypnotic Pattern from 5th, Hold Monster on one or two creatures from 9th), '
              'else its highest slot on an area spell; otherwise Vicious Mockery. Lore: Cutting Words (3rd) to turn a hit, '
              'Magical Discoveries\' Fireball (6th).')

    def long_rest(self, pc): pc.bi = max(1, pc.M); pc.given = {}
    def short_rest(self, pc):
        if pc.L >= 5: pc.bi = max(1, pc.M)   # Font of Inspiration

    def turn(self, pc, f):
        ba = False
        down = f.downed()
        if down and sum(pc.slots) > 0:   # Healing Word
            lvl = pc.slot(1); f.heal(pc, down[0], f.d(2 * lvl, 4) + pc.M); ba = True
        if not ba and pc.bi > (1 if pc.L >= 3 else 0):   # Bardic Inspiration to a companion who holds none
            o = next((o for o in f.allies() if o is not pc and id(o) not in pc.given), None)
            if o: pc.bi -= 1; pc.given[id(o)] = True
        ms = f.enemies()
        if not ba and f.round <= 3 and not pc.conc and sum(pc.slots) > 0 and self.control(pc, f, ms): return
        aw = f.awake()
        if not ba and f.round <= 3 and len(aw) >= 2:
            top = max([i + 1 for i in range(1, len(pc.slots)) if pc.slots[i] > 0], default=0)
            if top:
                pc.slots[top - 1] -= 1
                if top >= 3 and pc.L >= 6: area_spell(f, pc, top)   # Fireball and up
                else: f.area(pc, f.d(top + 1, 8), min(len(aw), 2), pc.dc)   # Shatter
                return
        m = f.target()
        if m and not f.save(m, pc.dc): f.hit(pc, m, f.d(cantrip_dice(f.L), 6)); m['dis_next'] = True   # Vicious Mockery

    def control(self, pc, f, ms):
        if pc.L >= 9 and pc.has_slot(5) and len(ms) <= 2:   # Hold Monster on the most dangerous
            pc.slots[4] -= 1; f.concentrate(pc, 'hold monster'); m = f.biggest(1)[0]
            if not f.save(m, pc.dc): m['para'] = pc
            return True
        if pc.L >= 5 and pc.has_slot(3) and len(ms) >= 2: pc.slots[2] -= 1; hypnotic_pattern(f, pc); return True
        if pc.L < 5 and pc.slots[0] >= 2 and len(ms) >= 2:   # Faerie Fire (keeping a slot for Healing Word)
            pc.slots[0] -= 1; f.concentrate(pc, 'faerie fire')
            for m in f.biggest(3):
                if not f.save(m, pc.dc): m['lit'] = pc
            return True
        return False

    def ally_missed(self, pc, f, attacker, total, need):
        if id(attacker) in pc.given:
            del pc.given[id(attacker)]
            return total + f.R.randint(1, bi_die(pc.L)) >= need
        return False

    def ally_defend(self, pc, f, a):
        if pc.L >= 3 and not pc.react and pc.bi > 0 and a.roll + a.m['atk'] - a.ac < bi_die(pc.L):   # Cutting Words (a Reaction)
            pc.react = True; pc.bi -= 1
            if a.roll + a.m['atk'] - f.R.randint(1, bi_die(pc.L)) < a.ac: a.hit = False


CLASS = Bard
