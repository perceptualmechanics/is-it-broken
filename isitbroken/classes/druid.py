"""Druid (SRD 5.2), Circle of the Land. Healing Word, Moonbeam / Conjure Animals, area spells, Land's Aid, Starry Wisp."""
from ..engine import Class, cantrip_dice, FULL

BLAST = {3: ((8, 6),), 4: ((2, 10), (4, 6)), 5: ((8, 8),), 6: ((9, 8),), 7: ((7, 10),), 8: ((12, 6),), 9: ((12, 8),)}   # Fireball, Ice Storm, Cone of Cold, Sunbeam, Fire Storm, Sunburst, ...
BLAST_K = {3: 2.5, 4: 2.5, 5: 2.5, 6: 2.5, 7: 3, 8: 4, 9: 3}


class Druid(Class):
    name = 'Druid'
    role = 'support'
    hit_die = 8
    con = 2
    ranged = True
    armor = 15                  # leather (11) + Dex 2 + shield
    caster = 'full'
    revivify = True
    POLICY = ('Healing Word (Bonus Action) on a fallen ally, and then no other slot that turn (one spell slot a turn). In rounds 1-3: a Concentration spell if none holds (Moonbeam at 3rd-4th, '
              'Conjure Animals with its lowest 3rd+ slot from 5th), else its highest 3rd+ slot on an area spell (5th+). Land\'s Aid on an ally '
              'below half (a Wild Shape use); otherwise Starry Wisp. Natural Recovery (6th), Nature\'s Sanctuary (14th; covers each ally 60% of the time).')

    def long_rest(self, pc): pc.ws = 2 if pc.L < 6 else 3 if pc.L < 17 else 4; pc.wsmax = pc.ws; pc.nr = pc.L >= 6
    def short_rest(self, pc):
        pc.ws = min(pc.wsmax, pc.ws + 1)
        if pc.nr and any(pc.slots[i] < FULL[pc.L][i] for i in range(min(5, len(pc.slots)))):   # Natural Recovery
            pc.nr = False; budget = (pc.L + 1) // 2
            for lv in range(min(5, len(pc.slots)), 0, -1):
                while budget >= lv and pc.slots[lv - 1] < FULL[pc.L][lv - 1]: pc.slots[lv - 1] += 1; budget -= lv

    def fight_start(self, pc, f): pc.sanct = False; pc.clvl = 0

    def tick(self, pc, f):   # the Concentration spell's damage each turn
        ms = f.awake()
        if not ms or not pc.conc: return
        if pc.conc == 'moonbeam':
            for m in sorted(ms, key=lambda x: -x['hp'])[:1 + (1 if f.R.random() < 0.3 else 0)]:
                x = f.d(pc.clvl, 10); f.hit(pc, m, x // 2 if f.save(m, pc.dc) else x)
        else:   # Conjure Animals
            for m in f.R.sample(ms, min(1 + (1 if f.R.random() < 0.7 else 0), len(ms))):
                if not f.save(m, pc.dc): f.hit(pc, m, f.d(pc.clvl, 10))

    def turn(self, pc, f):
        if f.round > 1: self.tick(pc, f)
        if not f.enemies(): return
        if f.L >= 20 and f.round == 1 and pc.ws == 0: pc.ws = 1   # Archdruid
        down = f.downed(); slotted = False
        if down and sum(pc.slots[:2]) > 0:
            lvl = pc.slot(1, 2); f.heal(pc, down[0], f.d(2 * lvl, 4) + pc.M); slotted = True   # Healing Word
        ms = f.enemies()
        if f.L >= 14 and not pc.sanct and f.round == 1 and len(ms) >= 2 and pc.ws > 0: pc.ws -= 1; pc.sanct = True; pc.inside = {o.seat for o in f.party if f.R.random() < 0.6}; return   # Nature's Sanctuary (60% of the party inside its cube)
        if not slotted and not pc.conc and f.round <= 3:
            if f.L >= 5:
                lv = next((lv for lv in range(3, min(5, len(pc.slots)) + 1) if pc.slots[lv - 1] > 0), 0)
                if lv: pc.slots[lv - 1] -= 1; f.concentrate(pc, 'animals'); pc.clvl = lv; self.tick(pc, f); return
            if pc.has_slot(2): pc.slots[1] -= 1; f.concentrate(pc, 'moonbeam'); pc.clvl = 2; self.tick(pc, f); return
        aw = f.awake()
        if not slotted and len(aw) >= 2 and f.round <= 3 and f.L >= 5:
            lvl = next((i + 1 for i in range(len(pc.slots) - 1, 1, -1) if pc.slots[i] > 0), 0)
            if lvl:
                pc.slots[lvl - 1] -= 1; x = sum(f.d(n, s) for n, s in BLAST[lvl])
                f.area(pc, x, min(len(aw), f.k_targets(BLAST_K[lvl])), pc.dc); return
        t = next((o for o in f.allies() if o.body.hp <= o.body.max * 0.5), None)
        if t and f.L >= 3 and pc.ws > 0:   # Land's Aid
            pc.ws -= 1; n = 4 if f.L >= 14 else 3 if f.L >= 10 else 2
            f.area(pc, f.d(n, 6), 1 if t.klass.role in ('front', 'striker') else 0, pc.dc); f.heal(pc, t, f.d(n, 6)); return
        m = f.target()
        if m:   # Starry Wisp
            h = f.attack(pc, m, pc.spell_atk)
            if h: f.hit(pc, m, f.d(cantrip_dice(f.L) * h, 8) + (pc.M if f.L >= 7 else 0))

    def ally_defend(self, pc, f, a):   # Nature's Sanctuary: Half Cover for allies in it (not a Reaction)
        if pc.sanct and a.p.seat in pc.inside and a.roll + a.m['atk'] < a.ac + 2: a.hit = False


CLASS = Druid
