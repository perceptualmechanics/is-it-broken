"""The rules, one number at a time. The proof (test_proof.py) checks whole outcomes, which are too coarse to see a single rule
played wrong: an official class that plays under strength lowers the bar every homebrew is judged against. Each test here
pins one SRD 5.2 rule the engine or an official class plays, and each was seen failing before it was trusted.

    python3 -m unittest
"""
import contextlib
import io
import os
import tempfile
import unittest

from isitbroken.__main__ import main
from isitbroken.classes import OFFICIAL
from isitbroken.engine import Class, Fight, PC, Sim
from isitbroken.verdict import load_config

CFG = load_config()
SAMPLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'sample_homebrew.py')
COMPANIONS = [OFFICIAL[c] for c in CFG['party']['companions']]


def sim_for(judged, L, seed=1, cfg=CFG):
    party = COMPANIONS + [judged]
    weights = [CFG['roles'][k.role] for k in party]
    return Sim(party, cfg, seed=seed, weights=weights)


def alone(name, L, monsters=1, **stats):
    """A rested official character in round 1 against monsters that can't hurt it: (class, character, fight)."""
    klass = OFFICIAL[name]
    mons = [dict(dict(hp=10**6, hp0=10**6, ac=10, atk=0, n=1, dmg=0, sv=0), **stats) for _ in range(monsters)]
    pc = PC(klass, L, 3); pc.reset_long()
    f = Fight(sim_for(klass, L), L, [pc], mons, 1); f.round = 1
    klass.fight_start(pc, f)
    return klass, pc, f


def slots_held(pc):
    return sum(getattr(pc, 'slots', [])) + getattr(pc, 'pact', 0)


class Pacing(unittest.TestCase):
    def test_fights_left_counts_to_the_next_rest(self):
        """TEMPLATE.md: `f.fights_left` is the fights left before the next rest, this one included."""
        seen = []

        class Probe(Class):
            name = 'Probe'
            POLICY = 'records fights_left'
            def fight_start(self, pc, f): seen.append(f.fights_left)

        # harmless monsters, so the day runs all its fights whatever the dice: a party wiped before the last fight would
        # end the day early and leave nothing to check there
        harmless = dict(CFG, monsters=dict(CFG['monsters'], damage_scale=[0] * 20))
        sim_for(Probe(), 5, cfg=harmless).run_day(5)
        expected = [n - j for n in CFG['day']['fights'] for j in range(n)]
        self.assertEqual(seen[:len(expected)], expected)


class OneSlotATurn(unittest.TestCase):
    def test_no_official_class_spends_two_spell_slots_on_one_turn(self):
        """SRD 5.2: on a turn, a character can expend only one spell slot to cast a spell."""
        for name, klass in OFFICIAL.items():
            for L in (1, 3, 5, 9, 11, 14, 17, 20):
                worst = 0
                original = type(klass).turn
                def counted(self, pc, f, original=original):
                    nonlocal worst
                    before = slots_held(pc)
                    original(self, pc, f)
                    worst = max(worst, before - slots_held(pc))
                with self.subTest(cls=name, level=L):
                    type(klass).turn = counted
                    try:
                        sim = sim_for(klass, L, seed=L)
                        for _ in range(15): sim.run_day(L)
                    finally:
                        type(klass).turn = original
                    self.assertLessEqual(worst, 1, f'{name} spent {worst} slots on one turn at level {L}')


class Fighter(unittest.TestCase):
    def crit_range(self, L):
        seen = set()
        f = Fight(sim_for(OFFICIAL['Fighter'], L), L, [], [dict(hp=999, hp0=999, ac=99, atk=0, n=1, dmg=0, sv=0)], 1)
        f.attack = lambda pc, m, bonus, adv=0, crit=20: seen.add(crit) or 0
        pc = PC(OFFICIAL['Fighter'], L, 0)
        OFFICIAL['Fighter'].swing(pc, f)
        return seen

    def test_champion_crit_range(self):
        """Champion: Improved Critical (19-20) at 3rd, Superior Critical (18-20) at 15th."""
        self.assertEqual(self.crit_range(2), {20})
        self.assertEqual(self.crit_range(3), {19})
        self.assertEqual(self.crit_range(14), {19})
        self.assertEqual(self.crit_range(15), {18})


class DeathSaves(unittest.TestCase):
    def saves_after(self, roll):
        f = Fight(sim_for(OFFICIAL['Fighter'], 5), 5, [], [], 1)
        f.r20 = lambda adv=0: roll
        pc = PC(OFFICIAL['Fighter'], 5, 0)
        pc.body.hp = 0
        f.death_save(pc)
        return pc.body

    def test_a_natural_1_counts_as_two_failures(self):
        self.assertEqual(self.saves_after(1).fails, 2)
        self.assertEqual(self.saves_after(9).fails, 1)
        self.assertEqual(self.saves_after(10).succ, 1)
        self.assertEqual(self.saves_after(20).hp, 1)


class Warlock(unittest.TestCase):
    def beams_on_the_hurl_turn(self, L, hits):
        w = OFFICIAL['Warlock']
        pc = PC(w, L, 3); pc.reset_long(); pc.conc = 'hex'
        mons = [dict(hp=10**6, hp0=10**6, ac=10, atk=0, n=1, dmg=0, sv=-99) for _ in range(4)]
        f = Fight(sim_for(w, L), L, [pc], mons, 1); f.round = 2
        attacks = []
        f.attack = lambda src, m, bonus, adv=0, crit=20: attacks.append(m) or (1 if hits else 0)
        w.turn(pc, f)
        return len(attacks)

    def test_hurl_through_hell_costs_one_monster_turn(self):
        """The creature is back at the end of the Warlock's next turn, so it misses one turn of its own, not two."""
        w, pc, f = alone('Warlock', 14, sv=-99)
        f.attack = lambda *a, **k: 1
        acted = []
        f.pick_target = lambda m: acted.append(f.round)
        f.round = 2; w.turn(pc, f); f.mon_turn(f.mons[0])
        f.round = 3; f.mon_turn(f.mons[0])
        self.assertEqual(acted, [3])

    def test_hurl_through_hell_rides_on_eldritch_blast(self):
        """Hurl Through Hell triggers on a hit; it adds no beam and takes none away (3 beams at 14th, 4 at 17th)."""
        for L, beams in ((14, 3), (16, 3), (17, 4)):
            for hits in (True, False):
                with self.subTest(level=L, hits=hits):
                    self.assertEqual(self.beams_on_the_hurl_turn(L, hits), beams)

    def test_circle_of_death_rolls_8d8(self):
        w, pc, f = alone('Warlock', 11, monsters=3)
        rolled = []
        f.d = lambda n, sides: rolled.append((n, sides)) or n
        w.turn(pc, f)
        self.assertEqual(rolled, [(8, 8)])


class Barbarian(unittest.TestCase):
    def rolls(self, hits, **condition):
        """The Advantage each attack roll of one turn is really made with."""
        b, pc, f = alone('Barbarian', 9, ac=10 if hits else 99, **condition)
        seen = []
        f.r20 = lambda adv=0: seen.append(adv) or (10 if hits else 2)
        b.turn(pc, f)
        return seen

    def test_brutal_strike_is_one_attack_roll(self):
        """Brutal Strike forgoes Advantage on one attack roll a turn, whether or not that roll hits."""
        self.assertEqual(self.rolls(hits=True), [0, 1])
        self.assertEqual(self.rolls(hits=False), [0, 1])

    def test_brutal_strike_forgoes_any_advantage(self):
        """It gives up any Advantage on the roll, the kind a Stunned target grants included."""
        self.assertEqual(self.rolls(hits=True, stun=1), [0, 1])

    def test_intimidating_presence_is_saved_against_each_turn(self):
        """A Frightened creature repeats the save at the end of each of its turns, and the fear lasts a minute at most."""
        for sv, turns in ((-99, 10), (99, 1)):
            b, pc, f = alone('Barbarian', 14, sv=-99)
            m = f.mons[0]; pc.raging = True
            b.turn(pc, f)
            m['sv'] = sv; frightened = 0
            for f.round in range(1, 15):
                frightened += m['fright'] >= f.round
                f.mon_turn(m)
            self.assertEqual(frightened, turns)


class AttackRolls(unittest.TestCase):
    def roll(self, name, nat, adv=0, inspired=False, **condition):
        """One attack roll at +0 against AC 15: (the Advantage it was made with, 0 miss / 1 hit / 2 Critical Hit)."""
        klass, pc, f = alone(name, 11, ac=15, **condition)
        seen = []
        f.r20 = lambda a=0: seen.append(a) or nat
        if inspired:
            bard = PC(OFFICIAL['Bard'], 11, 0); bard.reset_long(); bard.given = {id(pc): True}
            f.party.append(bard); f.R = type('Die', (), dict(randint=lambda s, lo, hi: hi))()
        h = f.attack(pc, f.mons[0], 0, adv=adv)
        return seen[0], h

    def test_advantage_and_disadvantage_cancel(self):
        self.assertEqual(self.roll('Fighter', 15, adv=-1, stun=1), (0, 1))
        self.assertEqual(self.roll('Fighter', 15, adv=0, stun=1), (1, 1))
        self.assertEqual(self.roll('Fighter', 15, adv=1, stun=1), (1, 1))

    def test_a_hit_on_a_paralyzed_creature_is_critical_only_from_within_5_feet(self):
        for name, h in (('Fighter', 2), ('Ranger', 1), ('Wizard', 1)):
            self.assertEqual(self.roll(name, 15, para=True)[1], h, name)
        self.assertEqual(self.roll('Fighter', 10, para=True, inspired=True)[1], 2, 'a miss turned into a hit is a hit')
        self.assertEqual(self.roll('Fighter', 10, inspired=True)[1], 1)


class MonsterTurns(unittest.TestCase):
    def turns(self, coin, rounds=3):
        """Who acts, in order, over a fight's first rounds: P the character, m the monster. coin: under 0.5, the monsters win initiative."""
        order = []

        class Probe(Class):
            name = 'Probe'
            POLICY = 'records its turns, spends its Reaction on every monster turn, and stuns the monster in round 2'
            def turn(self, pc, f):
                order.append('P')
                if f.round == 2: f.mons[0]['stun'] = f.round
                if f.round == rounds: f.mons[0]['hp'] = 0

        klass = Probe(); pc = PC(klass, 5, 3); pc.reset_long()
        f = Fight(sim_for(klass, 5), 5, [pc], [dict(hp=1, hp0=1, ac=10, atk=0, n=1, dmg=0, sv=0)], 1)
        f.R = type('Coin', (), dict(random=lambda s: coin))()
        def pick(m): order.append('m' if not pc.react else 'm, no Reaction'); pc.react = True
        f.pick_target = pick
        f.run()
        return order

    def test_initiative_holds_for_the_whole_fight(self):
        """Nobody acts twice running, a stun costs the monster its next turn, and a Reaction is back on its owner's turn."""
        self.assertEqual(self.turns(0.9), ['P', 'm', 'P', 'P'])
        self.assertEqual(self.turns(0.1), ['m', 'P', 'm', 'P', 'P'])

    def test_a_hit_on_an_unconscious_character_is_a_critical_hit(self):
        """SRD 5.2, Unconscious: a hit from within 5 feet is a Critical Hit, so two failed death saves."""
        c, pc, f = alone('Fighter', 5, atk=20)
        for hp, fails in ((0, 2), (pc.body.max, 0)):
            pc.body.hp = hp; pc.body.fails = 0
            f.r20 = lambda adv=0: 15
            f.mon_turn(f.mons[0])
            self.assertEqual(pc.body.fails, fails)

    def test_retaliation_asks_whether_the_halved_blow_leaves_it_standing(self):
        for raging, dmg, back in ((True, 15, 1), (True, 25, 0), (False, 15, 0), (False, 5, 1)):
            b, pc, f = alone('Barbarian', 10)
            pc.raging = raging; pc.body.hp = 10
            attacks = []
            f.attack = lambda *a, **k: attacks.append(a) or 0
            f.land(pc, dmg)
            with self.subTest(raging=raging, damage=dmg): self.assertEqual(len(attacks), back)


class Concentration(unittest.TestCase):
    def holds(self, dmg, total, temp=0):
        """Whether a Cleric keeps Concentration through dmg with a save that comes to total."""
        c, pc, f = alone('Cleric', 20)
        pc.body.max = pc.body.hp = 10**3; pc.body.temp = temp; pc.conc = 'spirit guardians'
        f.r20 = lambda adv=0: total - pc.con_save
        f.land(pc, dmg)
        return pc.conc is not None

    def test_the_save_is_10_or_half_the_damage_rounded_down_at_most_30(self):
        for dmg, dc in ((4, 10), (21, 10), (45, 22), (90, 30)):
            with self.subTest(damage=dmg):
                self.assertTrue(self.holds(dmg, dc))
                self.assertFalse(self.holds(dmg, dc - 1))

    def test_damage_taken_by_temporary_hit_points_is_still_damage(self):
        self.assertFalse(self.holds(30, 14, temp=20))
        self.assertFalse(self.holds(30, 14, temp=50))


class SubclassAndCapstone(unittest.TestCase):
    def test_steady_aim_starts_at_3rd(self):
        """Before it the Rogue's Sneak Attack rests on an ally beside the target, with no Advantage."""
        for L, adv in ((1, 0), (2, 0), (3, 1)):
            r, pc, f = alone('Rogue', L)
            seen = []
            f.attack = lambda src, m, bonus, adv=0, crit=20: seen.append(adv) or 0
            r.turn(pc, f)
            self.assertEqual(seen, [adv], f'level {L}')

    def test_life_domain_starts_at_3rd(self):
        """Disciple of Life adds 2 + the slot's level to a healing spell, and Preserve Life is a Life Cleric's: neither before 3rd."""
        for L, extra in ((1, 0), (2, 0), (3, 3)):
            c, pc, f = alone('Cleric', L)
            f.d = lambda n, size: 0
            ally = PC(OFFICIAL['Fighter'], L, 0); ally.body.hp = 0; f.party.append(ally)
            c.turn(pc, f)
            self.assertEqual(ally.body.hp, pc.M + extra, f'Disciple of Life at level {L}')
            hurt = [PC(OFFICIAL['Fighter'], L, i) for i in (0, 1)]
            for p in hurt: p.body.hp = 1
            f.party[1:] = hurt; before = pc.cd
            c.turn(pc, f)
            self.assertEqual(before - pc.cd, 1 if L >= 3 else 0, f'Preserve Life at level {L}')

    def test_dark_ones_blessing_starts_at_3rd(self):
        for L, temp in ((2, 0), (3, 3 + 3)):
            w, pc, f = alone('Warlock', L)
            w.dmg(pc, f, f.mons[0], 10**6)
            self.assertEqual(pc.body.temp, temp, f'level {L}')

    def test_potent_cantrip_starts_at_3rd(self):
        for L, hurts in ((2, False), (3, True)):
            w, pc, f = alone('Wizard', L, ac=99)
            w.turn(pc, f)
            self.assertEqual(pc.stats['dmg'] > 0, hurts, f'level {L}')

    def test_arcane_recovery_and_innate_sorcery_start_at_1st(self):
        w, pc, f = alone('Wizard', 1)
        pc.slots = [0]; pc.reset_short()
        self.assertEqual(pc.slots, [1])
        s, pc, f = alone('Sorcerer', 1)
        s.turn(pc, f)
        self.assertTrue(pc.inn)

    def test_magic_armor_is_only_for_classes_that_wear_armor(self):
        """The Barbarian and the Monk fight in Unarmored Defense: 10 + Dex + Con, and 10 + Dex + Wis."""
        for name, L, ac in (('Barbarian', 14, 15), ('Barbarian', 20, 17), ('Monk', 14, 18), ('Monk', 20, 22), ('Fighter', 14, 20)):
            self.assertEqual(PC(OFFICIAL[name], L, 0).body.ac, ac, f'{name} {L}')

    def test_draconic_sorcery_starts_at_3rd(self):
        """2024 subclasses come at 3rd: before it, no Draconic Resilience (no extra Hit Points, AC 10 + Dex)."""
        s = OFFICIAL['Sorcerer']
        base = lambda L: 6 + 2 + (L - 1) * (6 // 2 + 1 + 2)
        self.assertEqual(PC(s, 2, 0).body.max, base(2))
        self.assertEqual(PC(s, 2, 0).body.ac, 12)
        self.assertEqual(PC(s, 3, 0).body.max, base(3) + 3)
        self.assertEqual(PC(s, 3, 0).body.ac, 15)

    def test_monk_body_and_mind(self):
        """Body and Mind (20th): Dexterity and Wisdom +4, so the attack modifier +2 and Unarmored Defense +4 over 19th."""
        m = OFFICIAL['Monk']
        pc19, pc20 = PC(m, 19, 0), PC(m, 20, 0)
        self.assertEqual(pc20.M, pc19.M + 2)
        self.assertEqual(pc20.body.ac, pc19.body.ac + 4)
        self.assertEqual(pc20.kdc, pc19.kdc + 2)


class CommandLine(unittest.TestCase):
    def refused(self, *args):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            main([SAMPLE, *args])
        return e.exception.code

    def test_out_of_range_options_are_refused_with_a_reason(self):
        for args in (['--levels', '21'], ['--levels', '0'], ['--days', '0']):
            with self.subTest(args=args):
                self.assertIn(args[0], str(self.refused(*args)))

    def test_a_config_from_before_the_seeds_is_refused_with_a_reason(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'isitbroken', 'config.toml'), encoding='utf-8') as fh: text = fh.read()
        with tempfile.NamedTemporaryFile('w', suffix='.toml', encoding='utf-8') as old:
            old.write(text.replace('seeds = [2024, 2025, 2026]', 'seed = 2024')); old.flush()
            self.assertIn('needs seeds', str(self.refused('--config', old.name)))


if __name__ == '__main__':
    unittest.main()
