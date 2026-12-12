"""Refit config.toml's [monsters] damage_scale: by level, the multiplier on monster damage at which the standard party
(Fighter, Cleric, Rogue, Wizard) drops to 0 Hit Points about TARGET times a day. Run it only after changing the engine or the
official classes, then paste the printed list into config.toml. It is the one homemade calibration the tool rests on.

    python3 tools/fit_damage.py [TARGET]
"""
import os, sys, tomllib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from isitbroken.classes import OFFICIAL
from isitbroken.engine import run_level

TARGET = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
cfg = tomllib.load(open(os.path.join(os.path.dirname(__file__), '..', 'isitbroken', 'config.toml'), 'rb'))
cfg['run']['days'] = 300
party = [OFFICIAL[c] for c in ('Fighter', 'Cleric', 'Rogue')]
out = []
for L in range(1, 21):
    lo, hi = 0.2, 3.0
    for _ in range(9):
        mid = (lo + hi) / 2
        cfg['monsters']['damage_scale'] = [mid] * 20
        r = run_level(OFFICIAL['Wizard'], party, L, cfg['run']['seeds'][0], cfg, cfg['roles'])
        lo, hi = (mid, hi) if r['party_downs'] < TARGET else (lo, mid)
    out.append(round((lo + hi) / 2, 3)); print(L, out[-1], file=sys.stderr, flush=True)
print('damage_scale = ' + repr(out))
