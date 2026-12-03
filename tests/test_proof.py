"""The proof. One command runs all of it, in about a minute on a two-core laptop (it uses every core it finds):

    python3 -m unittest

1. Each official class, judged against the other eleven, comes back "not broken" at every level.
2. Two planted broken classes are flagged at the right levels: one doubles its damage from 5th level, one has a third of the Hit Points.
3. The sample homebrew class and the template load and run.
4. Every assumption the engine reads is written down in ASSUMPTIONS.md.

test_rules.py pins the rules one number at a time, which these outcomes are too coarse to see.
"""
import os
import re
import unittest

from isitbroken.classes import OFFICIAL
from isitbroken.engine import run_level
from isitbroken.verdict import judge, load_class, load_config, measure, official_specs, report

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANTED = os.path.join(ROOT, 'tests', 'planted')
DOUBLE = ('file', os.path.join(PLANTED, 'double_damage.py'))
THIRD = ('file', os.path.join(PLANTED, 'third_hp.py'))
SAMPLE = ('file', os.path.join(ROOT, 'examples', 'sample_homebrew.py'))


class Proof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = load_config()
        res = measure(official_specs() + [DOUBLE, THIRD, SAMPLE], cls.cfg)
        cls.refs = {s[1]: r for s, r in res.items() if s[0] == 'official'}
        cls.res = res

    def test_each_official_class_against_the_other_eleven(self):
        for name, mine in self.refs.items():
            others = {n: r for n, r in self.refs.items() if n != name}
            found = judge(mine, others, self.cfg['thresholds'])
            bad = {L: f for L, f in found.items() if f}
            self.assertEqual(bad, {}, f'{name} judged broken against the other eleven')

    def test_double_damage_from_5th_is_flagged_from_5th(self):
        found = judge(self.res[DOUBLE], self.refs, self.cfg['thresholds'])
        for L in range(1, 5): self.assertEqual(found[L], [], f'level {L} should pass (the doubling starts at 5th)')
        for L in range(5, 21): self.assertIn('damage', [k for k, _ in found[L]], f'level {L} should be flagged for damage')

    def test_a_third_of_the_hit_points_is_flagged_at_every_level(self):
        found = judge(self.res[THIRD], self.refs, self.cfg['thresholds'])
        for L in range(1, 21): self.assertIn('fragile', [k for k, _ in found[L]], f'level {L} should be flagged as fragile')

    def test_the_report_quotes_its_assumptions(self):
        k = load_class(SAMPLE)
        text, _ = report(k.name, 'examples/sample_homebrew.py', self.res[SAMPLE], self.refs, self.cfg, k, detail=True)
        for needle in ('Ran under these assumptions', 'homemade', 'Playtesting decides the rest', k.POLICY[:40], '| 20 |'):
            self.assertIn(needle, text)

    def test_template_loads_and_runs(self):
        k = load_class(('file', os.path.join(ROOT, 'examples', 'template.py')))
        self.assertTrue(k.name and k.POLICY)
        cfg = dict(self.cfg, run=dict(self.cfg['run'], days=3))
        companions = [OFFICIAL[c] for c in cfg['party']['companions']]
        for L in (1, 20):
            r = run_level(k, companions, L, cfg, cfg['roles'])
            self.assertGreater(r['dpr'] + r['hpr'], 0, f'the template did nothing at level {L}')


class Assumptions(unittest.TestCase):
    """The assumptions live in ASSUMPTIONS.md, never only in code: each config key and each official class's play is written there."""
    def test_every_config_key_and_class_is_documented(self):
        with open(os.path.join(ROOT, 'ASSUMPTIONS.md'), encoding='utf-8') as fh: doc = fh.read()
        cfg = load_config()
        for section, vals in cfg.items():
            for key in vals:
                self.assertIn(f'`{key}`', doc, f'config.toml [{section}] {key} is not explained in ASSUMPTIONS.md')
        for _, name in official_specs():
            self.assertTrue(re.search(rf'^\| {name} \|', doc, re.M), f'{name} has no row in ASSUMPTIONS.md')


if __name__ == '__main__':
    unittest.main()
