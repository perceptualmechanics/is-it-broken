"""The combat engine: a party of four against four level-appropriate monsters, over many adventuring days.

Lifted from a larger homebrew-testing engine and cut down to what one fight needs: the monster table and encounter budget, the
adventuring day (fights, Short Rests, Hit Point Dice, Revivify), initiative and the round loop, the monsters' targeting and attacks,
damage, Temporary Hit Points, Concentration, dropping to 0 Hit Points, death saves and massive damage. It names no class: each
class is a `Class` subclass (classes/*.py, or the user's own file) that plays its own turn and answers a few named moments.

Everything a run assumes (the companions, the role weights, the day, the monsters' damage) comes from config.toml.
"""
import random

# ---------------------------------------------------------------- numbers every character shares
def PB(L): return 2 + (L - 1) // 4                     # Proficiency Bonus
def MOD(L): return 3 if L < 4 else (4 if L < 8 else 5)   # the main ability's modifier: 16 at 1st, 18 at 4th, 20 at 8th
def ITEM(L): return 3 if L >= 18 else 2 if L >= 14 else 1 if L >= 8 else 0   # a magic weapon or focus: +1 at 8th, +2 at 14th, +3 at 18th
def cantrip_dice(L): return 4 if L >= 17 else 3 if L >= 11 else 2 if L >= 5 else 1

FULL = {1: [2], 2: [3], 3: [4, 2], 4: [4, 3], 5: [4, 3, 2], 6: [4, 3, 3], 7: [4, 3, 3, 1], 8: [4, 3, 3, 2],
        9: [4, 3, 3, 3, 1], 10: [4, 3, 3, 3, 2], 11: [4, 3, 3, 3, 2, 1], 12: [4, 3, 3, 3, 2, 1],
        13: [4, 3, 3, 3, 2, 1, 1], 14: [4, 3, 3, 3, 2, 1, 1], 15: [4, 3, 3, 3, 2, 1, 1, 1], 16: [4, 3, 3, 3, 2, 1, 1, 1],
        17: [4, 3, 3, 3, 2, 1, 1, 1, 1], 18: [4, 3, 3, 3, 3, 1, 1, 1, 1], 19: [4, 3, 3, 3, 3, 2, 1, 1, 1], 20: [4, 3, 3, 3, 3, 2, 2, 1, 1]}
HALF = {1: [2], 2: [2], 3: [3], 4: [3], 5: [4, 2], 6: [4, 2], 7: [4, 3], 8: [4, 3], 9: [4, 3, 2], 10: [4, 3, 2],
        11: [4, 3, 3], 12: [4, 3, 3], 13: [4, 3, 3, 1], 14: [4, 3, 3, 1], 15: [4, 3, 3, 2], 16: [4, 3, 3, 2],
        17: [4, 3, 3, 3, 1], 18: [4, 3, 3, 3, 1], 19: [4, 3, 3, 3, 2], 20: [4, 3, 3, 3, 2]}
def pact_slots(L): return 1 if L < 2 else 2 if L < 11 else 3 if L < 17 else 4
def pact_level(L): return min(5, (L + 1) // 2)

# Monsters by Challenge Rating: (XP, Hit Points, AC, attack bonus, damage per round, save bonus).
#   XP and AC: the 2014 DMG's monster statistics table (p. 274), checked against the dndR package's transcription of it.
#   Hit Points and attack bonus: close to the books' published monsters, on purpose, not the DMG table, which gives more Hit
#     Points and lower attack bonuses than published monsters have. Against Tom Edunn's fit to published monsters ("Monster
#     Baseline Stats", The Finished Book): Hit Points inside his range at CR 1-9 and 2-9% under it from CR 10; attack bonus
#     equal at 9 of CR 1-20, 1 over at CR 5 and 1-2 under at the rest. ASSUMPTIONS.md has the comparison.
#   Save bonus: the tool's own (the DMG table has no such column), one bonus for every save. Its derivation was not recorded
#     in the engine this table came from; it equals that engine's Monster Manual average Constitution save at CR 1/4-14 and
#     is 1 under it at CR 17 and 20.
#   Damage per round: not checked against the DMG table (the transcription leaves that column out); config.toml's fitted
#     multiplier scales it in any case.
CRT = {0.25: (50, 10, 13, 4, 5, 1), 0.5: (100, 18, 13, 4, 8, 1), 1: (200, 30, 13, 4, 11, 2), 2: (450, 45, 13, 5, 16, 2),
       3: (700, 60, 13, 5, 21, 3), 4: (1100, 75, 14, 6, 26, 3), 5: (1800, 100, 15, 7, 31, 4), 6: (2300, 115, 15, 7, 36, 4),
       7: (2900, 130, 15, 7, 41, 5), 8: (3900, 145, 16, 8, 46, 5), 9: (5000, 160, 16, 8, 51, 5), 10: (5900, 175, 17, 8, 56, 6),
       11: (7200, 190, 17, 9, 61, 6), 12: (8400, 205, 17, 9, 66, 6), 13: (10000, 220, 18, 10, 71, 7), 14: (11500, 235, 18, 10, 76, 7),
       15: (13000, 250, 18, 10, 81, 7), 16: (15000, 265, 18, 10, 86, 8), 17: (18000, 280, 19, 11, 91, 8), 18: (20000, 295, 19, 11, 96, 8),
       19: (22000, 310, 19, 11, 101, 9), 20: (25000, 330, 19, 12, 106, 9)}
# The 2024 encounter budget per character: (Low, Moderate, High) XP.
BUDGET = {1: (50, 75, 100), 2: (100, 150, 200), 3: (150, 225, 400), 4: (250, 375, 500), 5: (500, 750, 1100), 6: (600, 1000, 1400),
          7: (750, 1300, 1700), 8: (1000, 1700, 2100), 9: (1300, 2000, 2600), 10: (1600, 2300, 3100), 11: (1900, 2900, 4100),
          12: (2200, 3700, 4700), 13: (2600, 4200, 5400), 14: (2900, 4900, 6200), 15: (3300, 5400, 7800), 16: (3800, 6100, 9800),
          17: (4500, 7200, 11700), 18: (5000, 8700, 14200), 19: (5500, 10700, 17200), 20: (6400, 13200, 22000)}
DIFFICULTY = {'low': 0, 'moderate': 1, 'high': 2}


class Class:
    """A character class. Subclass it, set the numbers, and override `turn` (and any moment below that the class answers).

    State lives on the character (`pc`), never on the class: two characters of one class can share a party."""
    name = 'Unnamed class'
    role = 'striker'          # front | healer | striker | support | caster (config.toml [roles]: how readily monsters pick it)
    hit_die = 8
    con = 2                   # Constitution modifier
    armor = 14                # AC before magic armor; a number or {from level: AC}
    magic_armor = True        # +1 AC at 8th and +2 at 14th from magic armor (False for a class that wears none)
    con_save_proficient = False
    ranged = False            # its attack rolls come from beyond 5 feet (no automatic Critical Hit on a Paralyzed creature)
    caster = None             # None | 'full' | 'half' | 'pact': which spell slots the character has
    revivify = False          # casts Revivify on a dead ally between fights (from 5th, with a 3rd-level slot)
    POLICY = ''               # in plain words: when this class spends its resources (quoted in every report)

    # --- outside a fight
    def setup(self, pc): pass                     # once, when the character is built (after Hit Points and AC)
    def long_rest(self, pc): pass                 # every Long Rest (before the day)
    def short_rest(self, pc): pass                # every Short Rest (and the one a Long Rest includes)
    # --- in a fight
    def fight_start(self, pc, f): pass            # before initiative
    def turn(self, pc, f):                        # the character's turn (it is up and able to act)
        m = f.target()
        if m:
            h = f.attack(pc, m, pc.P + pc.M + pc.I)
            if h: f.hit(pc, m, f.d(h, 8) + pc.M + pc.I)
    def before_monsters(self, pc, f): pass        # each time the monsters are about to act (an aura that hurts them)
    def monster_attacking(self, pc, f, a): pass   # a monster attacks this character: change a.adv (Reckless Attack)
    def defend(self, pc, f, a): pass              # the roll is in (a.roll, a.ac, a.hit): a Reaction may set a.hit = False (Shield)
    def ally_defend(self, pc, f, a): pass         # the same, for an attack on anyone in the party (Cutting Words); check pc.react yourself
    def take_damage(self, pc, f, dmg): return dmg # a blow is about to land: return the damage after Resistance and the like
    def at_zero(self, pc, f): return False        # dropping to 0: True keeps the character up (set its Hit Points yourself)
    def ally_missed(self, pc, f, attacker, total, need): return False   # an ally's attack missed by need - total: True turns it into a hit
    def any_hit(self, pc, f, attacker, m, h): pass   # anyone in the party (itself included) hit monster m (h: 1 hit, 2 Critical Hit)
    def concentration_ended(self, pc, f): pass    # its Concentration spell ended
    def keeps_concentration(self, pc, f): return False   # True: damage can't break its Concentration now


class Body:
    def __init__(s, hp, ac):
        s.max = s.hp = hp; s.ac = ac; s.temp = 0; s.dead = False; s.fails = s.succ = 0; s.stable = False
    def up(s): return s.hp > 0 and not s.dead


class PC:
    def __init__(s, klass, L, seat):
        s.klass = klass; s.name = klass.name; s.L = L; s.seat = seat
        s.P = PB(L); s.M = MOD(L); s.I = ITEM(L)
        s.spell_atk = s.P + s.M + s.I; s.dc = 8 + s.P + s.M + s.I
        armor = klass.armor
        if isinstance(armor, dict): armor = [v for k, v in sorted(armor.items()) if L >= k][-1]
        ac = armor + (((1 if L >= 8 else 0) + (1 if L >= 14 else 0)) if klass.magic_armor else 0)
        s.con = klass.con; s.hd_size = klass.hit_die
        s.con_save = s.con + (s.P if klass.con_save_proficient else 0)
        hp = klass.hit_die + s.con + (L - 1) * (klass.hit_die // 2 + 1 + s.con)   # the Hit Die's average after 1st
        s.body = Body(hp, ac)
        s.stats = dict(dmg=0.0, heal=0.0, downs=0, deaths=0)
        s.conc = None; s.react = False
        klass.setup(s)
    def reset_long(s):
        k = s.klass.caster
        s.slots = list(FULL[s.L]) if k == 'full' else list(HALF[s.L]) if k == 'half' else []
        if k == 'pact': s.pact = pact_slots(s.L); s.pact_lv = pact_level(s.L)
        s.hd = s.L
        s.klass.long_rest(s); s.reset_short()
    def reset_short(s):
        if s.klass.caster == 'pact': s.pact = pact_slots(s.L)
        s.klass.short_rest(s)
    def slot(s, lo=1, hi=9):
        """Spend the lowest slot from level lo to hi; returns its level, or 0."""
        for i in range(lo - 1, min(hi, len(s.slots))):
            if s.slots[i] > 0: s.slots[i] -= 1; return i + 1
        return 0
    def top_slot(s, lo=1):
        """Spend the highest slot of level lo or more; returns its level, or 0."""
        for i in range(len(s.slots) - 1, lo - 2, -1):
            if s.slots[i] > 0: s.slots[i] -= 1; return i + 1
        return 0
    def has_slot(s, lv): return len(s.slots) >= lv and s.slots[lv - 1] > 0


class Attack:
    def __init__(s, **kw): s.__dict__.update(kw)


class Sim:
    """One configuration: a party (a list of Class instances) and config.toml's settings, run with one seeded die."""
    def __init__(s, party, cfg, seed, weights):
        s.party_classes = party; s.cfg = cfg; s.R = random.Random(seed); s.weights = weights
        s.dscale = cfg['monsters']['damage_scale']; s.diff = DIFFICULTY[cfg['monsters']['difficulty']]
        s.down_pick = cfg['monsters']['downed_pick']; s.nmon = cfg['monsters']['count']

    def d(s, n, size): return sum(s.R.randint(1, size) for _ in range(int(n)))
    def r20(s, adv=0):
        a = s.R.randint(1, 20)
        if adv > 0: a = max(a, s.R.randint(1, 20))
        if adv < 0: a = min(a, s.R.randint(1, 20))
        return a

    def encounter(s, L):
        budget = len(s.party_classes) * BUDGET[L][s.diff]
        fits = [k for k, v in CRT.items() if s.nmon * v[0] <= budget]
        c = max(fits) if fits else 0.25
        xp, hp, ac, atk, dpr, sv = CRT[c]
        scale = min(1.5, budget / (s.nmon * xp)); n_att = 3 if c >= 8 else 2
        return [dict(hp=hp * scale, hp0=hp * scale, ac=ac, atk=atk, n=n_att, dmg=dpr / n_att * s.dscale[L - 1], sv=sv) for _ in range(s.nmon)]

    def run_day(s, L):
        party = [PC(k, L, i) for i, k in enumerate(s.party_classes)]
        for p in party: p.reset_long()
        tpk = False; fights = rounds = 0
        segs = s.cfg['day']['fights']; to = s.cfg['day']['short_rest_heal_to']
        for i, nf in enumerate(segs):
            if i:   # a Short Rest
                for p in party:
                    p.reset_short(); b = p.body
                    if b.dead: continue
                    while b.hp < b.max * to and p.hd > 0: p.hd -= 1; b.hp = min(b.max, b.hp + s.d(1, p.hd_size) + p.con)
                    if b.hp <= 0: b.hp = 1
            for j in range(nf):
                f = Fight(s, L, party, s.encounter(L), fights_left=nf - j)
                res = f.run(); fights += 1; rounds += res['rounds']
                if res['tpk']: tpk = True; break
                for p in party:
                    if p.body.hp <= 0 and not p.body.dead: p.body.hp = 1   # stabilized and back on their feet after the fight
                    p.body.temp = 0; p.conc = None
                for p in party:   # Revivify
                    if p.body.dead and L >= 5:
                        for c in party:
                            if c.body.up() and c.klass.revivify and c.has_slot(3):
                                c.slots[2] -= 1; p.body.dead = False; p.body.hp = 1; p.body.fails = p.body.succ = 0; break
            if tpk: break
        return party, tpk, fights, rounds


class Fight:
    """One fight. A class's code reads and calls the names below (TEMPLATE.md lists them)."""
    def __init__(s, sim, L, party, mons, fights_left):
        s.sim = sim; s.L = L; s.party = party; s.mons = mons; s.round = 0; s.fights_left = fights_left
        s.d = sim.d; s.r20 = sim.r20; s.R = sim.R

    # --- what a class's turn reads
    def enemies(s): return [m for m in s.mons if m['hp'] > 0]
    def awake(s): return [m for m in s.enemies() if not m.get('hypno')]
    def allies(s): return [p for p in s.party if p.body.up()]
    def downed(s): return [p for p in s.party if not p.body.dead and p.body.hp <= 0]
    def target(s):
        """The party's target: the awake monster with the fewest Hit Points (a sleeping one only when none is awake)."""
        ms = s.enemies(); aw = [m for m in ms if not m.get('hypno')]
        return min(aw or ms, key=lambda x: x['hp']) if ms else None
    def biggest(s, k=1):
        """The k awake monsters that deal the most damage (the ones worth controlling)."""
        return sorted(s.awake() or s.enemies(), key=lambda x: (-x['dmg'] * x['n'], -x['hp']))[:k]

    # --- what a class's turn does
    def attack(s, src, m, bonus, adv=0, crit=20, flat=False):
        """An attack roll against monster m: 0 a miss, 1 a hit, 2 a Critical Hit. flat: it forgoes any Advantage (Brutal Strike)."""
        if m.get('hypno') or m.get('para') or m.get('lit') or m.get('stun', -9) >= s.round: adv = min(1, adv + 1)   # Disadvantage cancels it
        if flat: adv = min(0, adv)
        nat = s.r20(adv)
        if nat == 1: return 0
        if nat >= crit: h = 2
        elif nat + bonus >= m['ac'] or any(p.body.up() and p.klass.ally_missed(p, s, src, nat + bonus, m['ac']) for p in s.party):   # an ally may turn the miss (Bardic Inspiration)
            h = 2 if m.get('para') and not src.klass.ranged else 1   # a Paralyzed creature: a hit from within 5 feet is a Critical Hit
        else: h = 0
        if h:
            for p in s.party:
                if p.body.up(): p.klass.any_hit(p, s, src, m, h)
        return h
    def hit(s, src, m, amt):
        """Damage to monster m from src (credited to src's damage; a sleeping creature wakes)."""
        if amt <= 0 or m['hp'] <= 0: return
        m['hp'] -= amt; src.stats['dmg'] += amt
        if m.get('hypno'): m['hypno'] = None
    def save(s, m, dc, adv=0):
        """Monster m's saving throw against dc (one save bonus by Challenge Rating). True: it saved."""
        return s.r20(adv) + m['sv'] >= dc
    def area(s, src, dmg, k, dc, half=True):
        """An area spell: dmg to the k awake monsters with the fewest Hit Points, a save for half (or none)."""
        aw = s.awake() or s.enemies()
        for m in sorted(aw, key=lambda x: x['hp'])[:k]:
            s.hit(src, m, (dmg // 2 if half else 0) if s.save(m, dc) else dmg)
    def heal(s, src, p, amt):
        b = p.body
        if b.dead or amt <= 0: return 0
        if b.hp <= 0: b.hp = 0; b.fails = b.succ = 0; b.stable = False
        before = b.hp; b.hp = min(b.max, b.hp + amt); got = b.hp - before; src.stats['heal'] += got
        return got
    def k_targets(s, avg):
        """A fractional number of creatures caught (2.5: two, or three half the time)."""
        return int(avg) + (1 if s.R.random() < avg - int(avg) else 0)
    def concentrate(s, p, what):
        if p.conc: s.end_concentration(p)
        p.conc = what
    def end_concentration(s, p):
        if not p.conc: return
        p.conc = None
        for m in s.mons:
            for k in ('hypno', 'para', 'lit'):
                if m.get(k) is p: m[k] = None
        p.klass.concentration_ended(p, s)

    # --- the monsters
    def pick_target(s, m):
        opts = []
        for p in s.party:
            b = p.body
            if b.dead: continue
            if b.hp <= 0:
                if s.R.random() < s.sim.down_pick: opts.append((p, 2))
                continue
            opts.append((p, s.sim.weights[p.seat]))
        if not opts: return None
        x = s.R.random() * sum(w for _, w in opts)
        for p, w in opts:
            x -= w
            if x <= 0: return p
        return opts[-1][0]
    def mon_turn(s, m):
        if m['hp'] <= 0: return
        s.mon_act(m)
        if m.get('fright', -9) >= s.round and 'fright_dc' in m and s.save(m, m['fright_dc']): m['fright'] = -9   # the save at the end of its turn
    def mon_act(s, m):
        if m.get('hypno') or m.get('stun', -9) >= s.round: return
        if m.get('para'):
            if s.save(m, m['para'].dc): m['para'] = None   # the save at the end of its turn (Hold Monster)
            return
        for i in range(m['n']):
            if m['hp'] <= 0: return
            p = s.pick_target(m)
            if p is None: return
            a = Attack(m=m, p=p, adv=0, i=i)
            if m.get('dis_next'): a.adv = -1; m['dis_next'] = False
            if m.get('fright', -9) >= s.round and a.adv == 0: a.adv = -1
            if p.body.up(): p.klass.monster_attacking(p, s, a)
            else: a.adv = min(1, a.adv + 1)
            a.roll = s.r20(a.adv); a.ac = p.body.ac
            a.hit = a.roll == 20 or (a.roll != 1 and a.roll + m['atk'] >= a.ac)
            if a.hit and a.roll != 20 and p.body.up(): p.klass.defend(p, s, a)
            for q in s.party:
                if a.hit and a.roll != 20 and q.body.up(): q.klass.ally_defend(q, s, a)
            crit = a.roll == 20 or not p.body.up()   # an Unconscious character: a hit from within 5 feet is a Critical Hit
            if a.hit: s.land(p, m['dmg'] * (s.R.random() * 0.4 + 0.8) * (2 if crit else 1), crit)
    def land(s, p, dmg, crit=False):
        """A blow lands on character p."""
        b = p.body
        if b.dead: return
        if b.hp <= 0:   # a hit on a character at 0: a death-save failure (two on a Critical Hit)
            b.fails += 2 if crit else 1
            if b.fails >= 3: b.dead = True; p.stats['deaths'] += 1
            return
        dmg = p.klass.take_damage(p, s, dmg)
        if dmg <= 0: return
        soaked = min(b.temp, dmg); b.temp -= soaked; b.hp -= dmg - soaked
        if b.hp > 0:
            if p.conc and not p.klass.keeps_concentration(p, s) and s.r20() + p.con_save < min(30, max(10, dmg // 2)): s.end_concentration(p)
            return
        if p.klass.at_zero(p, s): return
        if -b.hp >= b.max:   # massive damage
            b.dead = True; b.hp = 0; p.stats['deaths'] += 1; s.end_concentration(p); return
        b.hp = 0; b.fails = b.succ = 0; b.stable = False; p.stats['downs'] += 1
        s.end_concentration(p)
    def death_save(s, p):
        b = p.body
        if b.dead or b.hp > 0 or b.stable: return
        roll = s.r20()
        if roll == 20: b.hp = 1; b.fails = b.succ = 0; return
        if roll < 10: b.fails += 2 if roll == 1 else 1   # a 1 counts as two failures
        else: b.succ += 1
        if b.fails >= 3: b.dead = True; p.stats['deaths'] += 1
        if b.succ >= 3: b.stable = True

    def run(s):
        for p in s.party: p.react = False
        for p in s.party:
            if p.body.up(): p.klass.fight_start(p, s)
        first_mon = s.R.random() < 0.5   # one initiative coin for the whole fight: half the time the monsters act first
        while True:
            s.round += 1
            # the monsters end every round; when they act first, round 1 opens with a turn of theirs too, and the two sides alternate from there
            for x in (['m'] if s.round == 1 and first_mon else []) + list(s.party) + ['m']:
                if x == 'm':
                    for p in s.party:
                        if p.body.up(): p.klass.before_monsters(p, s)
                    for m in s.mons: s.mon_turn(m)
                else:
                    x.react = False   # a Reaction is back at the start of its owner's turn
                    if x.body.hp <= 0 and not x.body.dead: s.death_save(x)
                    if x.body.up(): x.klass.turn(x, s)
                if not s.enemies(): return dict(rounds=s.round, tpk=False)
            if not s.allies(): return dict(rounds=s.round, tpk=True)
            if s.round >= 30: return dict(rounds=s.round, tpk=False)


def run_level(judged, companions, L, seed, cfg, roles, judged_role=None):
    """Run cfg's days at level L from one seed with the judged class in the fourth seat. Returns the seat's and the party's numbers."""
    party = list(companions) + [judged]
    weights = [roles[k.role] for k in companions] + [roles[judged_role or judged.role]]
    sim = Sim(party, cfg, seed=seed * 1000 + L, weights=weights)
    days = cfg['run']['days']
    dmg = heal = downs = deaths = pdowns = tpks = rounds = fights = 0
    for _ in range(days):
        pcs, tpk, f, r = sim.run_day(L)
        seat = pcs[-1]
        dmg += seat.stats['dmg']; heal += seat.stats['heal']; downs += seat.stats['downs']; deaths += seat.stats['deaths']
        pdowns += sum(p.stats['downs'] for p in pcs); tpks += tpk; rounds += r; fights += f
    rounds = max(1, rounds)
    return dict(dpr=dmg / rounds, hpr=heal / rounds, downs=downs / days, deaths=deaths / days, party_downs=pdowns / days,
                tpk=tpks / days, rounds_per_fight=rounds / max(1, fights))
