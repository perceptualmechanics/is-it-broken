"""Wizard (SRD 5.2), Evoker. Mage Armor, Fire Bolt, area spells, Shield."""
from ..engine import Class, cantrip_dice, FULL
from ._spells import area_spell, shield


class Wizard(Class):
    name = 'Wizard'
    role = 'caster'
    hit_die = 6
    con = 2
    ranged = True
    armor = 15                  # Mage Armor (13 + Dex 2)
    magic_armor = False
    caster = 'full'
    POLICY = ('Its highest slot (2nd+ from 3rd) on an area spell in rounds 1-2 while two or more creatures stand; otherwise Fire Bolt. '
              'Shield (1st) when it turns a hit. Arcane Recovery on the first Short Rest. Evoker: Potent Cantrip (3rd), Empowered Evocation (10th).')

    def long_rest(self, pc): pc.recovered = False

    def short_rest(self, pc):
        if not pc.recovered and getattr(pc, 'slots', None) is not None and pc.slots != FULL[pc.L]:
            pc.recovered = True; budget = (pc.L + 1) // 2   # Arcane Recovery
            for lv in range(min(5, len(pc.slots)), 0, -1):
                while budget >= lv and pc.slots[lv - 1] < FULL[pc.L][lv - 1]: pc.slots[lv - 1] += 1; budget -= lv

    def turn(self, pc, f):
        if f.round <= 2 and len(f.enemies()) >= 2:
            lvl = pc.top_slot(2 if f.L >= 3 else 1)
            if lvl: area_spell(f, pc, lvl, bonus=pc.M if f.L >= 10 else 0); return
        m = f.target()
        if not m: return
        h = f.attack(pc, m, pc.spell_atk)
        if h: f.hit(pc, m, f.d(cantrip_dice(f.L) * h, 10))
        elif f.L >= 3: f.hit(pc, m, f.d(cantrip_dice(f.L), 10) // 2)   # Potent Cantrip

    def defend(self, pc, f, a): shield(f, pc, a)


CLASS = Wizard
