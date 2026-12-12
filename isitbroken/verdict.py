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
    spec, L, seed, cfg, role = args
    from .classes import OFFICIAL
    companions = [OFFICIAL[c] for c in cfg['party']['companions']]
    return seed, spec, L, run_level(load_class(spec), companions, L, seed, cfg, cfg['roles'], judged_role=role)


def measure(specs, cfg, role=None, levels=LEVELS, workers=None):
    """[{spec: {level: numbers}}, ...], one for each of config.toml's seeds, run in parallel across the machine's cores."""
    seeds = cfg['run']['seeds']
    jobs = [(spec, L, seed, cfg, role if spec[0] == 'file' else None) for seed in seeds for spec in specs for L in levels]
    out = {seed: {spec: {} for spec in specs} for seed in seeds}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for seed, spec, L, r in ex.map(_one, jobs, chunksize=1):
            out[seed][spec][L] = r
    return list(out.values())


def average(runs):
    """One class's numbers averaged over its runs (a list of {level: numbers})."""
    return {L: {k: sum(r[L][k] for r in runs) / len(runs) for k in runs[0][L]} for L in runs[0]}


def official_specs():
    from .classes import OFFICIAL
    return [('official', n) for n in OFFICIAL]


def officials(run):
    """The official classes' numbers in one of measure's runs: {name: {level: numbers}}."""
    return {what: r for (kind, what), r in run.items() if kind == 'official'}


def judge(mine, refs, th):
    """Compare one class's numbers (mine: {level: numbers}) with the reference classes' (refs: {name: {level: numbers}}), all
    from one seed. Returns {level: [kind, ...]}: the lines it crosses there."""
    out = {}
    for L, me in mine.items():
        rs = [r[L] for r in refs.values()]
        top = lambda k: max(r[k] for r in rs)
        f = []
        if me['dpr'] > th['damage_high'] * top('dpr'): f.append('damage')
        if me['hpr'] > th['healing_floor'] and me['hpr'] > th['healing_high'] * top('hpr'): f.append('healing')
        if _output(me) < th['output_low'] * min(map(_output, rs)): f.append('weak')
        if me['downs'] > th['drops_high'] * top('downs') and me['downs'] - top('downs') >= th['drops_margin']: f.append('fragile')
        out[L] = f
    return out


def verdict(mine, refs, th):
    """Judge a class at every seed (mine and refs: lists, one entry a seed). Returns {level: {kind: the share of seeds it is
    flagged at}}: 1 is broken, less is borderline, and an empty dict is not obviously broken."""
    runs = [judge(m, r, th) for m, r in zip(mine, refs)]
    out = {}
    for L in mine[0]:
        flags = [k for run in runs for k in run[L]]
        out[L] = {k: flags.count(k) / len(runs) for k in LABEL if k in flags}
    return out


def _output(r): return r['dpr'] + r['hpr']


def _reason(kind, me, rs):
    """In plain words, how far a class's numbers at one level (me) are from the official classes' (rs: {name: numbers})."""
    if kind == 'damage':
        top = max(rs, key=lambda n: rs[n]['dpr'])
        return f"about {me['dpr'] / rs[top]['dpr']:.1f}x the damage per round of the strongest official class ({top})"
    if kind == 'healing':
        top = max(rs, key=lambda n: rs[n]['hpr'])
        return f"about {me['hpr'] / max(0.01, rs[top]['hpr']):.1f}x the healing per round of the most healing official class ({top})"
    if kind == 'weak':
        low = min(rs, key=lambda n: _output(rs[n]))
        return f"about {_output(me) / _output(rs[low]):.2f}x the damage and healing per round of the weakest official class ({low})"
    most = max(rs, key=lambda n: rs[n]['downs'])
    return f"drops to 0 Hit Points {me['downs']:.1f} times a day, against {rs[most]['downs']:.1f} for the most-dropped official class ({most})"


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
        f"  day: {sum(cfg['day']['fights'])} fights, a Short Rest after each group of {cfg['day']['fights']}; {cfg['run']['days']} days a level at each of {len(cfg['run']['seeds'])} seeds ({', '.join(map(str, cfg['run']['seeds']))});",
        f"  thresholds (homemade): damage over {th['damage_high']:g}x the top official class; healing over {th['healing_high']:g}x; damage + healing under "
        f"{th['output_low']:g}x the lowest; drops over {th['drops_high']:g}x the most-dropped (and +{th['drops_margin']:g} a day);",
        f"  how {klass.name} spends its resources (its class file's POLICY): {klass.POLICY or '(the class file gives no POLICY)'}",
    ]
    return '\n'.join(lines)


def report(name, path, mine, refs, cfg, klass, role=None, detail=False):
    """The verdict in words, from a class's numbers and the official classes' at every seed (lists, as verdict takes them)."""
    th = cfg['thresholds']
    found = verdict(mine, refs, th)
    mine = average(mine); refs = {name: average([r[name] for r in refs]) for name in refs[0]}
    broken = {L: [k for k, share in f.items() if share == 1] for L, f in found.items()}
    border = {L: [] if broken[L] else list(f) for L, f in found.items()}

    def lines(flags):
        for kind in LABEL:
            Ls = [L for L in sorted(flags) if kind in flags[L]]
            if not Ls: continue
            worst = max(Ls, key=lambda L: _sev(mine[L], kind))
            at = '' if found[worst][kind] == 1 else f' (over the line at {found[worst][kind]:.0%} of the seeds)'
            yield (f"  level{'s' if len(Ls) > 1 else ''} {_ranges(Ls)}: {LABEL[kind]}. At its worst, level {worst}{at}: "
                   f"{_reason(kind, mine[worst], {name: r[worst] for name, r in refs.items()})}.")

    bad = [L for L in sorted(found) if broken[L]]
    unsure = [L for L in sorted(found) if border[L]]
    out = [f'Is It Broken?  {name}  ({path})', '']
    if not bad and not unsure:
        out.append(f'NOT OBVIOUSLY BROKEN at any level from {min(found)} to {max(found)}.')
        out.append('Its damage, healing and how often it drops stay inside the range of the 12 SRD 5.2 classes, by this tool\'s margins.')
    if bad: out += [f'BROKEN at level{"s" if len(bad) > 1 else ""} {_ranges(bad)}.', *lines(broken)]
    if unsure:
        out.append(f'BORDERLINE at level{"s" if len(unsure) > 1 else ""} {_ranges(unsure)}: over a line at some seeds and not at others, so the dice decide it.')
        out += lines(border)
    close = closest_call({L: me for L, me in mine.items() if not found[L]}, refs, th)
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
        low = min(rs, key=lambda n: _output(rs[n]))
        cands = [(me['dpr'] / rs[top_d]['dpr'] / th['damage_high'],
                  f"level {L}, {me['dpr'] / rs[top_d]['dpr']:.2f}x the damage of {top_d} (the line is {th['damage_high']:g}x)"),
                 (me['downs'] / max(0.01, rs[most]['downs']) / th['drops_high'],
                  f"level {L}, {me['downs']:.2f} drops a day against {rs[most]['downs']:.2f} for {most} (the line is {th['drops_high']:g}x)"),
                 (th['output_low'] * _output(rs[low]) / max(0.01, _output(me)),
                  f"level {L}, {_output(me) / _output(rs[low]):.2f}x the damage and healing of {low} (the line is {th['output_low']:g}x)")]
        if me['hpr'] > th['healing_floor']:
            top_h = max(rs, key=lambda n: rs[n]['hpr'])
            cands.append((me['hpr'] / max(0.01, rs[top_h]['hpr']) / th['healing_high'],
                          f"level {L}, {me['hpr'] / max(0.01, rs[top_h]['hpr']):.2f}x the healing of {top_h} (the line is {th['healing_high']:g}x)"))
        for r, text in cands:
            if r < 1 and (best is None or r > best[0]): best = (r, text)
    return best[1] if best else None


def _sev(me, kind):
    return {'damage': me['dpr'], 'healing': me['hpr'], 'weak': -_output(me), 'fragile': me['downs']}[kind]


def detail_table(mine, refs, found):
    rows = ['| Lvl | Damage/round (official low-high) | Healing/round (official high) | Drops/day (official low-high) | Party drops/day | Verdict |',
            '|---|---|---|---|---|---|']
    for L in sorted(mine):
        me = mine[L]; rs = [r[L] for r in refs.values()]
        dl, dh = min(r['dpr'] for r in rs), max(r['dpr'] for r in rs)
        hh = max(r['hpr'] for r in rs)
        wl, wh = min(r['downs'] for r in rs), max(r['downs'] for r in rs)
        v = ', '.join(k if share == 1 else f'borderline {k} ({share:.0%} of seeds)' for k, share in found[L].items()) or 'ok'
        rows.append(f"| {L} | {me['dpr']:.1f} ({dl:.1f}-{dh:.1f}) | {me['hpr']:.1f} ({hh:.1f}) | {me['downs']:.2f} ({wl:.2f}-{wh:.2f}) | {me['party_downs']:.2f} | {v} |")
    return '\n'.join(rows)
