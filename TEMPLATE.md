# Writing a class file

A class file is one plain Python file. Start from [`examples/template.py`](examples/template.py), or read
[`examples/sample_homebrew.py`](examples/sample_homebrew.py) and the twelve official classes in `isitbroken/classes/`,
which are written the same way.

```python
from isitbroken import Class

class MyClass(Class):
    name = 'My Class'
    role = 'striker'     # front | healer | striker | support | caster
    hit_die = 8
    POLICY = 'When it spends its resources, in plain words.'
    def turn(self, pc, f): ...

CLASS = MyClass
```

Then: `python3 -m isitbroken path/to/my_class.py` (add `--detail` for the level-by-level table, `--role front` to try another role).

## The numbers a class sets

| Name | Default | Meaning |
|---|---|---|
| `name` | | shown in the report |
| `role` | `striker` | where it stands, so how often monsters pick it (ASSUMPTIONS.md) |
| `hit_die` | 8 | 6, 8, 10 or 12 |
| `con` | 2 | Constitution modifier |
| `armor` | 14 | AC before magic armor; or `{level: AC}` |
| `magic_armor` | True | +1 AC at 8th, +2 at 14th |
| `con_save_proficient` | False | for Concentration saves |
| `ranged` | False | its attack rolls come from beyond 5 feet, so a hit on a paralyzed monster isn't automatically a Critical Hit |
| `caster` | None | `'full'`, `'half'` or `'pact'` spell slots |
| `revivify` | False | raises a dead ally between fights (5th+, a 3rd-level slot) |
| `POLICY` | | when it spends its resources; quoted in every report |

## The character, `pc`

`pc.L` level, `pc.P` Proficiency Bonus, `pc.M` main ability modifier (+3, +4 at 4th, +5 at 8th), `pc.I` magic weapon or focus
bonus (+1 at 8th, +2 at 14th, +3 at 18th), `pc.spell_atk`, `pc.dc`, `pc.con`, `pc.con_save`.
`pc.body`: `hp`, `max`, `ac`, `temp` (Temporary Hit Points). `pc.slots`: slots left by level (`pc.slots[0]` is 1st);
`pc.slot(lo, hi)` spends the lowest slot in that range and returns its level (0 if none), `pc.top_slot(lo)` the highest,
`pc.has_slot(lv)`. A `'pact'` caster has `pc.pact` slots of level `pc.pact_lv`. `pc.react`: True once its Reaction is spent,
until its next turn. `pc.conc`: its Concentration spell's name, or None. Keep your own resources on `pc`.

## The fight, `f`

| Name | What it does |
|---|---|
| `f.L`, `f.round` | the level; the round (1 first) |
| `f.d(n, size)`, `f.r20(adv)` | dice: n dice of a size; a d20 (adv 1 Advantage, -1 Disadvantage) |
| `f.target()` | the awake monster with the fewest Hit Points |
| `f.biggest(k)` | the k awake monsters that deal the most damage |
| `f.enemies()`, `f.awake()` | the monsters standing; those not asleep |
| `f.allies()`, `f.downed()` | the party standing; the party at 0 Hit Points (not dead) |
| `f.attack(pc, m, bonus, adv=0, crit=20, flat=False)` | an attack roll: 0 miss, 1 hit, 2 Critical Hit (double your dice); `flat` forgoes any Advantage, a condition's included |
| `f.hit(pc, m, amount)` | deal damage to a monster |
| `f.save(m, dc, adv=0)` | a monster's save: True if it saved |
| `f.area(pc, damage, k, dc)` | damage to the k weakest awake monsters, a save for half |
| `f.heal(pc, ally, amount)` | healing (picks up an ally at 0) |
| `f.concentrate(pc, name)`, `f.end_concentration(pc)` | start or end a Concentration spell |
| `f.fights_left` | fights left before the next rest, this one included (for pacing resources) |
| `f.k_targets(avg)` | a whole number of creatures caught, from an average (2.5: two or three) |

A monster `m` is a dict: `hp`, `hp0` (its maximum), `ac`, `atk`, `n` (attacks), `dmg` (per attack), `sv` (save bonus).
Conditions the engine reads: `m['hypno'] = pc` (asleep until damaged; ends with your Concentration), `m['para'] = pc`
(paralyzed, repeats the save each turn), `m['lit'] = pc` (attacks against it have Advantage), `m['stun'] = f.round`
(loses its turn this round), `m['fright'] = f.round + n` (Disadvantage on its attacks; with `m['fright_dc'] = pc.dc` too, it
repeats the save each turn), `m['dis_next'] = True` (Disadvantage on its next attack).

## The moments a class can answer

Override any of these on your class; each gets the character and the fight.

| Method | When | Return |
|---|---|---|
| `setup(pc)` | once, when built | |
| `long_rest(pc)`, `short_rest(pc)` | every rest (a Long Rest includes a Short Rest) | |
| `fight_start(pc, f)` | before initiative | |
| `turn(pc, f)` | its turn | |
| `before_monsters(pc, f)` | each time the monsters are about to act (an aura) | |
| `monster_attacking(pc, f, a)` | a monster attacks it: change `a.adv` | |
| `defend(pc, f, a)` | a hit is rolled against it (`a.roll`, `a.ac`, `a.m`): set `a.hit = False` to turn it | |
| `ally_defend(pc, f, a)` | the same, for a hit on anyone (`a.p` is the target); a Reaction checks and sets `pc.react` itself | |
| `take_damage(pc, f, dmg)` | a blow lands on it | the damage after Resistance |
| `at_zero(pc, f)` | it drops to 0 | True to stay up (set `pc.body.hp`) |
| `ally_missed(pc, f, attacker, total, need)` | an ally's attack missed | True to turn it into a hit |
| `any_hit(pc, f, attacker, m, h)` | anyone in the party hit monster `m` with an attack roll (before its damage) | |
| `keeps_concentration(pc, f)` | it takes damage while concentrating | True: no save needed |
| `concentration_ended(pc, f)` | its Concentration spell ended | |
