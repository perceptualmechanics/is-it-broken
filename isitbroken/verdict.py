"""Measure a class level by level, compare it with the official classes, and say in plain words whether it is obviously broken."""
import importlib.util
import os
import sys
import tomllib
from concurrent.futures import ProcessPoolExecutor

from .engine import Class, run_level

HERE = os.path.dirname(os.path.abspath(__file__))
LEVELS = list(range(1, 21))


def load_config(path=None):
    with open(path or os.path.join(HERE, 'config.toml'), 'rb') as fh:
        return tomllib.load(fh)


def load_class(spec):
    """A class from ('official', name) or ('file', path). A class file defines CLASS: a Class subclass (or an instance of one)."""
    kind, what = spec
    if kind == 'official':
        from .classes import OFFICIAL
        return OFFICIAL[what]
    name = 'isitbroken_user_' + os.path.splitext(os.path.basename(what))[0]
    s = importlib.util.spec_from_file_location(name, what)
    if s is None: raise SystemExit(f'is-it-broken: cannot read {what} as a Python file')
    mod = importlib.util.module_from_spec(s); sys.modules[name] = mod; s.loader.exec_module(mod)
    k = getattr(mod, 'CLASS', None)
    if k is None: raise SystemExit(f'is-it-broken: {what} defines no CLASS (see TEMPLATE.md)')
    k = k() if isinstance(k, type) else k
    if not isinstance(k, Class): raise SystemExit(f'is-it-broken: CLASS in {what} is not an isitbroken.Class')
    return k


def _one(args):
    spec, L, cfg, role = args
    from .classes import OFFICIAL
    companions = [OFFICIAL[c] for c in cfg['party']['companions']]
    return spec, L, run_level(load_class(spec), companions, L, cfg, cfg['roles'], judged_role=role)


def measure(specs, cfg, role=None, levels=LEVELS, workers=None):
    """{spec: {level: numbers}} for each class spec, run in parallel across the machine's cores."""
    jobs = [(spec, L, cfg, role if spec[0] == 'file' else None) for spec in specs for L in levels]
    out = {spec: {} for spec in specs}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for spec, L, r in ex.map(_one, jobs, chunksize=1):
            out[spec][L] = r
    return out


def official_specs():
    from .classes import OFFICIAL
    return [('official', n) for n in OFFICIAL]


def judge(mine, refs, th):
    """Compare one class's numbers (mine: {level: numbers}) with the reference classes' (refs: {name: {level: numbers}}).
    Returns {level: [finding, ...]}; a finding is (kind, plain-words reason). An empty list: not obviously broken there."""
    out = {}
    for L, me in mine.items():
        rs = {n: r[L] for n, r in refs.items() if L in r}
        f = []
        top_d = max(rs, key=lambda n: rs[n]['dpr'])
        if me['dpr'] > th['damage_high'] * rs[top_d]['dpr']:
            f.append(('damage', f"about {me['dpr'] / rs[top_d]['dpr']:.1f}x the damage per round of the strongest official class ({top_d})"))
        top_h = max(rs, key=lambda n: rs[n]['hpr'])
        if me['hpr'] > th['healing_floor'] and me['hpr'] > th['healing_high'] * rs[top_h]['hpr']:
            f.append(('healing', f"about {me['hpr'] / max(0.01, rs[top_h]['hpr']):.1f}x the healing per round of the most healing official class ({top_h})"))
        out_ = lambda r: r['dpr'] + r['hpr']
        low = min(rs, key=lambda n: out_(rs[n]))
        if out_(me) < th['output_low'] * out_(rs[low]):
            f.append(('weak', f"about {out_(me) / out_(rs[low]):.2f}x the damage and healing per round of the weakest official class ({low})"))
        most = max(rs, key=lambda n: rs[n]['downs'])
        if me['downs'] > th['drops_high'] * rs[most]['downs'] and me['downs'] - rs[most]['downs'] >= th['drops_margin']:
            f.append(('fragile', f"drops to 0 Hit Points {me['downs']:.1f} times a day, against {rs[most]['downs']:.1f} for the most-dropped official class ({most})"))
        out[L] = f
    return out


def _ranges(levels):
    """[1, 2, 3, 7] -> '1-3, 7'"""
    out, start, prev = [], None, None
    for L in levels:
        if start is None: start = prev = L
        elif L == prev + 1: prev = L
        else: out.append(f'{start}-{prev}' if prev > start else f'{start}'); start = prev = L
    if start is not None: out.append(f'{start}-{prev}' if prev > start else f'{start}')
    return ', '.join(out)


def assumptions_text(cfg, klass, role):
    role = role or klass.role
    comp = ', '.join(f"{c}" for c in cfg['party']['companions'])
    th = cfg['thresholds']
    lines = [
        'Ran under these assumptions (ASSUMPTIONS.md explains each; config.toml holds them):',
        f"  party: {comp}, and the judged class in the fourth seat, played as {role} (monster target weight {cfg['roles'][role]:g});",
        f"  roles: " + ', '.join(f'{k} {v:g}' for k, v in cfg['roles'].items()) + '; monsters pick standing characters at random by these weights;',
        f"  monsters: {cfg['monsters']['count']} alike, {cfg['monsters']['difficulty']} 2024 budget, damage tuned so the standard party drops about twice a day;",
        f"  day: {sum(cfg['day']['fights'])} fights, a Short Rest after each group of {cfg['day']['fights']}; {cfg['run']['days']} days a level; seed {cfg['run']['seed']};",
        f"  thresholds (homemade): damage over {th['damage_high']:g}x the top official class; healing over {th['healing_high']:g}x; damage + healing under "
        f"{th['output_low']:g}x the lowest; drops over {th['drops_high']:g}x the most-dropped (and +{th['drops_margin']:g} a day);",
        f"  how {klass.name} spends its resources (its class file's POLICY): {klass.POLICY or '(the class file gives no POLICY)'}",
    ]
    return '\n'.join(lines)


def report(name, path, mine, refs, cfg, klass, role=None, detail=False):
    th = cfg['thresholds']
    found = judge(mine, refs, th)
    bad = [L for L in sorted(found) if found[L]]
    out = [f'Is It Broken?  {name}  ({path})', '']
    if not bad:
        out.append(f'NOT OBVIOUSLY BROKEN at any level from {min(found)} to {max(found)}.')
        out.append('Its damage, healing and how often it drops stay inside the range of the 12 SRD 5.2 classes, by this tool\'s margins.')
    else:
        out.append(f'BROKEN at level{"s" if len(bad) > 1 else ""} {_ranges(bad)}.')
        groups = {}
        for L in bad:
            for kind, _ in found[L]: groups.setdefault(kind, []).append(L)
        for kind, Ls in groups.items():
            worst = max(Ls, key=lambda L: _sev(mine[L], kind))
            reason = next(r for k, r in found[worst] if k == kind)
            out.append(f'  levels {_ranges(Ls)}: {LABEL[kind]}. At its worst, level {worst}: {reason}.')
    close = closest_call(mine, refs, th)
    if close: out.append(f'Closest call: {close}.')
    out += ['', 'Normal practice: compare a new class with the official classes at the same level, then playtest. This tool automates only that',
            'coarse comparison. Its thresholds are homemade, not a published standard. Playtesting decides the rest.', '',
            assumptions_text(cfg, klass, role)]
    if detail:
        out += ['', detail_table(mine, refs, found)]
    else:
        out += ['', 'Run again with --detail for the level-by-level numbers.']
    return '\n'.join(out), found


LABEL = {'damage': 'far more damage than any official class', 'healing': 'far more healing than any official class',
         'weak': 'far less damage and healing than any official class', 'fragile': 'drops to 0 Hit Points far more often than any official class'}


def closest_call(mine, refs, th):
    """The level and measure where the class comes nearest a line without crossing it (or None)."""
    best = None
    for L, me in mine.items():
        rs = {n: r[L] for n, r in refs.items()}
        top_d = max(rs, key=lambda n: rs[n]['dpr']); most = max(rs, key=lambda n: rs[n]['downs'])
        low = min(rs, key=lambda n: rs[n]['dpr'] + rs[n]['hpr'])
        cands = [(me['dpr'] / rs[top_d]['dpr'] / th['damage_high'],
                  f"level {L}, {me['dpr'] / rs[top_d]['dpr']:.2f}x the damage of {top_d} (the line is {th['damage_high']:g}x)"),
                 (me['downs'] / max(0.01, rs[most]['downs']) / th['drops_high'],
                  f"level {L}, {me['downs']:.2f} drops a day against {rs[most]['downs']:.2f} for {most} (the line is {th['drops_high']:g}x)"),
                 (th['output_low'] * (rs[low]['dpr'] + rs[low]['hpr']) / max(0.01, me['dpr'] + me['hpr']),
                  f"level {L}, {(me['dpr'] + me['hpr']) / (rs[low]['dpr'] + rs[low]['hpr']):.2f}x the damage and healing of {low} (the line is {th['output_low']:g}x)")]
        if me['hpr'] > th['healing_floor']:
            top_h = max(rs, key=lambda n: rs[n]['hpr'])
            cands.append((me['hpr'] / max(0.01, rs[top_h]['hpr']) / th['healing_high'],
                          f"level {L}, {me['hpr'] / max(0.01, rs[top_h]['hpr']):.2f}x the healing of {top_h} (the line is {th['healing_high']:g}x)"))
        for r, text in cands:
            if r < 1 and (best is None or r > best[0]): best = (r, text)
    return best[1] if best else None


def _sev(me, kind):
    return {'damage': me['dpr'], 'healing': me['hpr'], 'weak': -(me['dpr'] + me['hpr']), 'fragile': me['downs']}[kind]


def detail_table(mine, refs, found):
    rows = ['| Lvl | Damage/round (official low-high) | Healing/round (official high) | Drops/day (official low-high) | Party drops/day | Verdict |',
            '|---|---|---|---|---|---|']
    for L in sorted(mine):
        me = mine[L]; rs = [r[L] for r in refs.values()]
        dl, dh = min(r['dpr'] for r in rs), max(r['dpr'] for r in rs)
        hh = max(r['hpr'] for r in rs)
        wl, wh = min(r['downs'] for r in rs), max(r['downs'] for r in rs)
        v = ', '.join(k for k, _ in found[L]) or 'ok'
        rows.append(f"| {L} | {me['dpr']:.1f} ({dl:.1f}-{dh:.1f}) | {me['hpr']:.1f} ({hh:.1f}) | {me['downs']:.2f} ({wl:.2f}-{wh:.2f}) | {me['party_downs']:.2f} | {v} |")
    return '\n'.join(rows)
