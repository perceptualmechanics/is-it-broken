"""The proof. One command runs all of it, in about four minutes on a two-core laptop (it uses every core it finds):

    python3 -m unittest

1. Each official class, judged against the other eleven, comes back neither broken nor borderline at any level.
2. Two planted broken classes are flagged at the right levels, at every seed: one doubles its damage from 5th level, one has a third of the Hit Points.
3. The sample homebrew class and the template load and run.
4. A level that only some seeds flag is borderline, not broken.
5. Every setting the engine reads is written down in ASSUMPTIONS.md with its value, and the README's thresholds match.

test_rules.py pins the rules one number at a time, which these outcomes are too coarse to see.
"""
import os
import re
import unittest

from isitbroken.classes import OFFICIAL
from isitbroken.engine import run_level
from isitbroken.verdict import load_class, load_config, measure, official_specs, officials, report, verdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANTED = os.path.join(ROOT, 'tests', 'planted')
DOUBLE = ('file', os.path.join(PLANTED, 'double_damage.py'))
THIRD = ('file', os.path.join(PLANTED, 'third_hp.py'))
SAMPLE = ('file', os.path.join(ROOT, 'examples', 'sample_homebrew.py'))


class Proof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = load_config()
        cls.runs = measure(official_specs() + [DOUBLE, THIRD, SAMPLE], cls.cfg)
        cls.refs = [officials(r) for r in cls.runs]

    def judged(self, spec):
        return verdict([r[spec] for r in self.runs], self.refs, self.cfg['thresholds'])

    def test_each_official_class_against_the_other_eleven(self):
        for name in self.refs[0]:
            others = [{n: r for n, r in refs.items() if n != name} for refs in self.refs]
            found = verdict([refs[name] for refs in self.refs], others, self.cfg['thresholds'])
            bad = {L: f for L, f in found.items() if f}
            self.assertEqual(bad, {}, f'{name} judged broken or borderline against the other eleven')

    def test_double_damage_from_5th_is_flagged_from_5th(self):
        found = self.judged(DOUBLE)
        for L in range(1, 5): self.assertEqual(found[L], {}, f'level {L} should pass (the doubling starts at 5th)')
        for L in range(5, 21): self.assertEqual(found[L].get('damage'), 1, f'level {L} should be flagged for damage at every seed')

    def test_a_third_of_the_hit_points_is_flagged_at_every_level(self):
        found = self.judged(THIRD)
        for L in range(1, 21): self.assertEqual(found[L].get('fragile'), 1, f'level {L} should be flagged as fragile at every seed')

    def test_the_report_quotes_its_assumptions(self):
        k = load_class(SAMPLE)
        text, _ = report(k.name, 'examples/sample_homebrew.py', [r[SAMPLE] for r in self.runs], self.refs, self.cfg, k, detail=True)
        for needle in ('Ran under these assumptions', 'homemade', 'Playtesting decides the rest', k.POLICY[:40], '| 20 |'):
            self.assertIn(needle, text)

    def test_template_loads_and_runs(self):
        k = load_class(('file', os.path.join(ROOT, 'examples', 'template.py')))
        self.assertTrue(k.name and k.POLICY)
        cfg = dict(self.cfg, run=dict(self.cfg['run'], days=3))
        companions = [OFFICIAL[c] for c in cfg['party']['companions']]
        for L in (1, 20):
            r = run_level(k, companions, L, cfg['run']['seeds'][0], cfg, cfg['roles'])
            self.assertGreater(r['dpr'] + r['hpr'], 0, f'the template did nothing at level {L}')


class Seeds(unittest.TestCase):
    def test_a_flag_that_not_every_seed_agrees_on_is_borderline(self):
        """Only a line crossed at every seed is called broken: one seed's dice are not a verdict."""
        cfg = load_config()
        numbers = lambda dpr: dict(dpr=dpr, hpr=0, downs=1, party_downs=2)
        refs = [{'Fighter': {1: numbers(10), 2: numbers(10), 3: numbers(10)}}] * 2
        over, under = 10 * cfg['thresholds']['damage_high'] + 1, 10
        mine = [{1: numbers(over), 2: numbers(over), 3: numbers(under)}, {1: numbers(over), 2: numbers(under), 3: numbers(under)}]
        self.assertEqual(verdict(mine, refs, cfg['thresholds']), {1: {'damage': 1}, 2: {'damage': 0.5}, 3: {}})
        text, _ = report('Probe', 'probe.py', mine, refs, cfg, OFFICIAL['Fighter'])
        self.assertIn('\nBROKEN at level 1.\n', text)
        self.assertIn('\nBORDERLINE at level 2:', text)


class Assumptions(unittest.TestCase):
    """The assumptions live in ASSUMPTIONS.md, never only in code: each config key and each official class's play is written there."""
    def test_every_setting_and_class_is_documented(self):
        """Each setting stands in ASSUMPTIONS.md with its value, as `key` (value); damage_scale's twenty are config.toml's alone."""
        with open(os.path.join(ROOT, 'ASSUMPTIONS.md'), encoding='utf-8') as fh: doc = fh.read()
        words = lambda v: ', '.join(map(str, v)) if isinstance(v, list) else v if isinstance(v, str) else f'{v:g}'
        for section, vals in load_config().items():
            for key, v in vals.items():
                stated = f'`{key}`' if key == 'damage_scale' else f'`{key}` ({words(v)})'
                self.assertTrue(stated in ' '.join(doc.split()), f'config.toml [{section}]: ASSUMPTIONS.md does not say {stated}')
        for _, name in official_specs():
            self.assertTrue(re.search(rf'^\| {name} \|', doc, re.M), f'{name} has no row in ASSUMPTIONS.md')

    def test_the_readme_states_the_thresholds(self):
        with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as fh: doc = ' '.join(fh.read().split())
        th = load_config()['thresholds']
        for line in (f"damage per round above {th['damage_high']:g}x the strongest",
                     f"healing per round above {th['healing_high']:g}x the most healing official class's, and above {th['healing_floor']:g} Hit Points",
                     f"damage plus healing per round below {th['output_low']:g}x the weakest",
                     f"drops to 0 Hit Points above {th['drops_high']:g}x the most-dropped official class's, and at least {th['drops_margin']:g} more a day"):
            self.assertTrue(line in doc, f'README.md does not say "{line}"')


if __name__ == '__main__':
    unittest.main()
