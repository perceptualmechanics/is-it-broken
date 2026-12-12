"""Sorcerer (SRD 5.2), Draconic Sorcery. Sorcerous Burst, area spells, Innate Sorcery, Shield."""
from ..engine import Class, cantrip_dice
from ._spells import area_spell, shield


class Sorcerer(Class):
    name = 'Sorcerer'
    role = 'caster'
    hit_die = 6
    con = 2
    ranged = True
    armor = {1: 12, 3: 15, 4: 16, 8: 17}   # 10 + Dex 2; Draconic Resilience (3rd) adds Cha
    magic_armor = False
    con_save_proficient = True
    caster = 'full'
    POLICY = ('Innate Sorcery in round 1 (two uses a Long Rest, then 2 Sorcery Points from 7th); its highest slot on an area spell in rounds 1-2 '
              'while two or more creatures stand; otherwise Sorcerous Burst. Shield (1st) when it turns a hit. Sorcery Points become slots '
              'when the slots run out. Elemental Affinity from 6th.')

    def setup(self, pc):
        if pc.L >= 3: pc.body.max += pc.L; pc.body.hp = pc.body.max   # Draconic Resilience (3rd): +1 Hit Point a Sorcerer level
    def long_rest(self, pc): pc.sp = pc.L if pc.L >= 2 else 0; pc.innate = 2; pc.restored = False
    def short_rest(self, pc):
        if pc.L >= 5 and not pc.restored and pc.sp < pc.L: pc.restored = True; pc.sp = min(pc.L, pc.sp + pc.L // 2)   # Sorcerous Restoration

    def fight_start(self, pc, f): pc.inn = False

    def turn(self, pc, f):
        if f.round == 1:
            if pc.innate > 0: pc.innate -= 1; pc.inn = True
            elif f.L >= 7 and pc.sp >= 4: pc.sp -= 2; pc.inn = True
        dc = pc.dc + (1 if pc.inn else 0)
        aff = pc.M if f.L >= 6 else 0
        if f.round <= 2 and len(f.enemies()) >= 2:
            lvl = pc.top_slot(2 if f.L >= 3 else 1)
            if not lvl and f.L >= 5 and pc.sp >= 5: pc.sp -= 5; lvl = 3   # Font of Magic: a 3rd-level slot
            if lvl: area_spell(f, pc, lvl, bonus=aff, dc=dc); return
        m = f.target()
        if not m: return
        h = f.attack(pc, m, pc.spell_atk, adv=1 if pc.inn else 0)
        if h:
            n = cantrip_dice(f.L) * h; x = extra = 0
            while n > 0:
                r = f.R.randint(1, 8); x += r; n -= 1
                if r == 8 and extra < max(1, pc.M): extra += 1; n += 1   # Sorcerous Burst explodes
            f.hit(pc, m, x + aff)

    def defend(self, pc, f, a): shield(f, pc, a)


CLASS = Sorcerer
