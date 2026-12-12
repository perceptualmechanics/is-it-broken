"""Cleric (SRD 5.2), Life Domain. Medium armor and a shield."""
from ..engine import Class, cantrip_dice


class Cleric(Class):
    name = 'Cleric'
    role = 'healer'
    hit_die = 8
    con = 2
    armor = 18                  # medium armor and a shield (as the source engine set it)
    caster = 'full'
    revivify = True
    POLICY = ('Healing Word (Bonus Action, lowest slot) on a fallen ally, and then no other slot that turn (one spell slot a turn); Preserve Life (3rd) when two allies are below half; '
              'Heal (6th) on an ally below 30% from 11th; Spirit Guardians (3rd-5th) in rounds 1-2 from 5th; otherwise Sacred Flame.')

    def cd_max(self, L): return 0 if L < 2 else 2 if L < 6 else 3 if L < 18 else 4   # Channel Divinity uses
    def long_rest(self, pc): pc.cd = self.cd_max(pc.L)
    def short_rest(self, pc): pc.cd = min(pc.cd + 1, self.cd_max(pc.L))

    def fight_start(self, pc, f): pc.sg = 0

    def turn(self, pc, f):
        down = f.downed(); slotted = False
        if down and sum(pc.slots) > 0:   # Healing Word; Disciple of Life (3rd): 2 + the slot's level more
            lvl = pc.slot(1); f.heal(pc, down[0], f.d(2 * lvl, 4) + pc.M + (2 + lvl if f.L >= 3 else 0)); slotted = True
        hurt = [o for o in f.allies() if o.body.hp < o.body.max * 0.5]
        if not slotted and f.L >= 11 and pc.has_slot(6):
            crit = [o for o in f.allies() if o.body.hp < o.body.max * 0.3]
            if crit: pc.slots[5] -= 1; f.heal(pc, crit[0], 70 + 8); return   # Heal
        if pc.cd and f.L >= 3 and len(hurt) >= 2:   # Preserve Life
            pc.cd -= 1; pool = 5 * f.L
            for o in sorted(hurt, key=lambda o: o.body.hp / o.body.max):
                give = min(pool, o.body.max // 2 - o.body.hp)
                if give > 0: f.heal(pc, o, give); pool -= give
            return
        if not slotted and f.L >= 5 and not pc.conc and f.round <= 2:
            lvl = pc.slot(3, 5)
            if lvl: f.concentrate(pc, 'spirit guardians'); pc.sg = lvl; return
        m = f.target()
        if m and not f.save(m, pc.dc): f.hit(pc, m, f.d(cantrip_dice(f.L), 8) + (pc.M if f.L >= 7 else 0))   # Sacred Flame; Blessed Strikes

    def before_monsters(self, pc, f):
        if pc.conc != 'spirit guardians': return
        for m in (f.awake() or f.enemies())[:2]:   # two creatures in the aura each round
            dmg = f.d(pc.sg, 8)
            f.hit(pc, m, dmg // 2 if f.save(m, pc.dc) else dmg)


CLASS = Cleric
