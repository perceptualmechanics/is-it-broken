"""Fighter (SRD 5.2), Champion. Longsword and shield with the Dueling style."""
from ..engine import Class


class Fighter(Class):
    name = 'Fighter'
    role = 'front'
    hit_die = 10
    con = 3
    armor = 18                  # plate and shield
    con_save_proficient = True
    POLICY = ('Action Surge in round 1 of the first fight after each rest; Second Wind when below 40% of its Hit Points. '
              'Champion: Critical Hits on 19-20 from 3rd and 18-20 from 15th, Survivor from 18th.')

    def attacks(self, L): return 4 if L >= 20 else 3 if L >= 11 else 2 if L >= 5 else 1
    def crit(self, L): return 18 if L >= 15 else 19 if L >= 3 else 20   # Improved, then Superior Critical

    def long_rest(self, pc):
        pc.wind = 2 if pc.L < 4 else 3 if pc.L < 10 else 4

    def short_rest(self, pc):
        pc.surge = 1 if pc.L < 17 else 2
        pc.wind = min(pc.wind + 1, 2 if pc.L < 4 else 3 if pc.L < 10 else 4)

    def swing(self, pc, f):
        for _ in range(self.attacks(f.L)):
            m = f.target()
            if not m: return
            h = f.attack(pc, m, pc.P + pc.M + pc.I, crit=self.crit(f.L))
            if h: f.hit(pc, m, f.d(h, 8) + pc.M + 2 + pc.I)

    def turn(self, pc, f):
        b = pc.body
        if f.L >= 18 and b.hp < b.max / 2: f.heal(pc, pc, 5 + pc.con)   # Survivor (Heroic Rally)
        if b.hp < b.max * 0.4 and pc.wind: pc.wind -= 1; f.heal(pc, pc, f.d(1, 10) + f.L)   # Second Wind (a Bonus Action)
        self.swing(pc, f)
        if f.round == 1 and f.L >= 2 and pc.surge: pc.surge -= 1; self.swing(pc, f)   # Action Surge


CLASS = Fighter
