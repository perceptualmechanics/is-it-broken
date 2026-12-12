# Is It Broken?

**Is this homebrew D&D 5e class obviously broken at any level, 1 to 20?** This tool answers yes, no or borderline for each
level, with the reason in plain words: "level 5: about 2.1x the damage per round of the strongest official class", or "level
11: drops to 0 Hit Points far more often than any official class". It doesn't tune anything and it doesn't rate subclasses
against tight bands. It looks for the obvious.

## Normal practice, and what this tool does

Homebrewers check a new class by comparing it with the official classes at the same level (damage per round, Hit Points and
AC, resources per rest), then playtesting it. This tool automates only that first, coarse comparison. It plays your class
and each of the 12 SRD 5.2 classes in the same seat of the same party, against the same monsters with the same dice, over a
few hundred adventuring days at each level, from several seeds. Then it says where your class falls far outside the range of
all twelve. The monsters are built to be like the books' published monsters, not the DMG's monster-building table;
ASSUMPTIONS.md says where each of their numbers comes from.

**The thresholds it uses are homemade** (they are this tool's own, not a published standard), and every report says so.
[ASSUMPTIONS.md](ASSUMPTIONS.md) lists them, with every other choice the simulation makes. A "not broken" verdict means
"not obviously out of line in combat numbers". It doesn't mean balanced, fun or finished. **Playtesting decides the rest.**

## Run it

You need Python 3.11 or later and nothing else (standard library only). From this folder:

```
python3 -m isitbroken examples/sample_homebrew.py            # the verdict, on one screen
python3 -m isitbroken examples/sample_homebrew.py --detail   # plus the level-by-level numbers
```

A run takes about three minutes on a two-core laptop (it uses every core it finds), because it judges the class afresh from
each seed in `config.toml`. Options: `--role front` plays the class in another role, `--levels 1,5,11,17` runs only those
levels, `--days 100` runs a quicker, noisier pass, and `--config my.toml` swaps in your own copy of the assumptions.

## Your class

A class is one Python file: start from [examples/template.py](examples/template.py). [TEMPLATE.md](TEMPLATE.md) lists
everything a class can set, read and answer. [examples/sample_homebrew.py](examples/sample_homebrew.py) is a worked
example, and the official classes in `isitbroken/classes/` are written the same way.

Two things in your file move the verdict most:

- **`role`**: where the class stands, so how often monsters attack it. A front-liner draws three times the attacks of a
  caster standing back. Name the role it really plays at the table.
- **`POLICY` and `turn`**: when it spends its resources. The report quotes your `POLICY`, so anyone reading the verdict can
  see how the class was played.

## Reading the verdict

The first screen gives the answer, the reasons by level, the closest call among the levels that crossed no line, and the
assumptions the run used. `--detail` adds a table: your class's damage per round, healing per round and drops per day at
each level, beside the official classes' range.

A level is flagged at a seed when your class's numbers, compared with all twelve official classes at that level, show:

- damage per round above 1.6x the strongest official class's;
- healing per round above 3x the most healing official class's, and above 3 Hit Points;
- damage plus healing per round below 0.4x the weakest official class's;
- drops to 0 Hit Points above 2x the most-dropped official class's, and at least 0.5 more a day.

A level flagged at every seed is **broken**. A level flagged at only some of them is **borderline**: the class sits so near a
line that the dice decide which side it lands on, so look there first when you playtest.

If a verdict surprises you, first ask whether the tool is wrong: check the role, check the policy, and read ASSUMPTIONS.md.
The engine has no map, no conditions beyond a handful, and nothing outside combat.

## The proof

```
python3 -m unittest
```

runs all of it in about four minutes on two cores:

- each official class, judged against the other eleven, comes back neither broken nor borderline at any level;
- a planted Barbarian whose damage doubles from 5th level is broken at levels 5 to 20, and not even borderline before;
- a planted Paladin with a third of its Hit Points is broken, as fragile, at every level;
- a level that only some seeds flag is reported as borderline;
- the sample class and the template load and run, and the report quotes its assumptions;
- ASSUMPTIONS.md states every setting in `config.toml` with its value, and explains every official class.

How coarse is it? A Fighter whose damage doubles from 5th (`tests/planted/double_fighter.py`) is **not** flagged: the
official Barbarian already hits so hard in this engine that the doubled Fighter reaches at most about 1.55x the strongest
official class's damage, at 20th, just under the line. "Obviously broken" means outside everything official.

## What's here

```
isitbroken/engine.py        the combat engine: monsters, the day, the round, damage and death
isitbroken/classes/         the 12 SRD 5.2 classes (one file each)
isitbroken/verdict.py       the comparison and the report
isitbroken/config.toml      the assumptions, as numbers
ASSUMPTIONS.md              the assumptions, in words
TEMPLATE.md                 how to write a class file
examples/                   the template and a sample homebrew class
tests/                      the proof, and the planted broken classes
tools/fit_damage.py         refits the monster damage calibration (only after changing the engine or the classes)
```

## Licence and attribution

Code: MIT ([LICENSE](LICENSE)).

This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at
https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License,
available at https://creativecommons.org/licenses/by/4.0/legalcode. See [NOTICE](NOTICE). Not affiliated with or endorsed by
Wizards of the Coast.
