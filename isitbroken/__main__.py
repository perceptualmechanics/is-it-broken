"""python3 -m isitbroken path/to/class.py [--detail] [--role ROLE] [--days N] [--levels 1,5,11] [--config FILE]"""
import argparse
import os
import sys
import time

from .verdict import LEVELS, load_class, load_config, measure, official_specs, officials, report


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -m isitbroken', description='Is this homebrew D&D 5e class obviously broken at any level, 1 to 20?')
    ap.add_argument('class_file', help='a Python file that defines CLASS (see TEMPLATE.md)')
    ap.add_argument('--detail', action='store_true', help='add the level-by-level numbers under the verdict')
    ap.add_argument('--role', help='play the class in this role instead of the one its file names (front, healer, striker, support, caster)')
    ap.add_argument('--days', type=int, help='adventuring days per level (default: config.toml [run] days)')
    ap.add_argument('--levels', help='only these levels, e.g. 1,5,11,17 (default: 1 to 20)')
    ap.add_argument('--config', help='another config file in place of the built-in config.toml')
    a = ap.parse_args(argv)
    if not os.path.exists(a.class_file): sys.exit(f'is-it-broken: no file {a.class_file}')
    cfg = load_config(a.config)
    if not cfg['run'].get('seeds'): sys.exit(f'is-it-broken: --config {a.config}: [run] needs seeds, a list such as [2024, 2025, 2026], in place of seed')
    if a.days is not None:
        if a.days < 1: sys.exit(f'is-it-broken: --days {a.days}: at least 1')
        cfg['run']['days'] = a.days
    if a.role and a.role not in cfg['roles']: sys.exit(f"is-it-broken: --role {a.role}: one of {', '.join(cfg['roles'])}")
    levels = [int(x) for x in a.levels.split(',')] if a.levels else LEVELS
    if bad := [L for L in levels if L not in LEVELS]: sys.exit(f'is-it-broken: --levels: {bad} outside 1 to 20')
    spec = ('file', os.path.abspath(a.class_file))
    klass = load_class(spec)
    t = time.time()
    print(f'Running {klass.name} and the 12 official classes, {len(levels)} level(s), {cfg["run"]["days"]} days at each of {len(cfg["run"]["seeds"])} seeds...', file=sys.stderr, flush=True)
    runs = measure([spec] + official_specs(), cfg, role=a.role, levels=levels)
    text, _ = report(klass.name, a.class_file, [r[spec] for r in runs], [officials(r) for r in runs], cfg, klass, role=a.role, detail=a.detail)
    print(text)
    print(f'\n({time.time() - t:.0f} s)', file=sys.stderr)


if __name__ == '__main__':
    main()
