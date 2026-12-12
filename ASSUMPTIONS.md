# Assumptions

Every verdict rests on the choices below. They live here and in `isitbroken/config.toml`, never only in code, and every
report quotes the ones it ran under. Each setting is named as it is in `config.toml`, with its value after it; a test holds
the two together. If a verdict surprises you, read this page first: the assumption may be what's wrong, not the class.

## Who fights, and where they stand

- **The party.** Three companions, `companions` (Fighter, Cleric, Rogue), and the class being judged in the fourth seat.
  Each official class is measured in that same fourth seat, beside the same three, against the same monsters, with the same dice.
- **Roles decide who gets hit.** A monster picks among the standing characters at random, weighted by the role each one
  plays (`[roles]`): `front` (3) stands in melee and holds the line, `healer` (2) is in reach of the front line, `striker`
  (1.5) is in and out of melee, or a skirmishing archer, `support` (1.25) is a caster a step behind the line, and `caster`
  (1) stays back. There is no map: the weights stand in for positioning. Each class file names its role; `--role` plays it
  in another. A class played as `front` draws three times the attacks of one played as `caster`, so **its role moves its
  verdict more than almost anything else**. Check that the role in your file is where the class really stands at the table.
- **Who heals.** The companion Cleric picks up a fallen character with Healing Word, uses Preserve Life when two allies are below half
  (from 3rd), and casts Heal on an ally below 30% from 11th. The judged class heals only if its own file says so.
- **How the party picks a target.** Every character attacks the awake monster with the fewest Hit Points (focus fire), and leaves a
  monster that an ally put to sleep alone while any other is awake.

## The monsters

- `count` (4) monsters in every fight, all the same creature, from one table by Challenge Rating (`CRT` in `engine.py`). The
  Challenge Rating is the highest whose four creatures fit the 2024 encounter budget at the `difficulty` (moderate) chosen,
  of Low, Moderate and High; leftover budget raises their Hit Points (up to half again).
- **Where the table's numbers come from.** The monsters are meant to be like the ones in the books, so the table follows
  published monsters where they and the DMG's monster statistics table (2014, p. 274) disagree. That table gives monsters
  more Hit Points and lower attack bonuses than published monsters have.
  - **XP and AC** are the DMG table's, checked against the dndR package's transcription of it.
  - **Hit Points** are below the DMG table's at every CR: about a quarter of it at CR 1/4, 38% at CR 1, 72% at CR 5, 82% at
    CR 10, 87% at CR 20. Against Tom Edunn's fit to published monsters ("Monster Baseline Stats", in *The Finished Book*),
    they sit inside his range at CR 1 to 9 and 2-9% under it from CR 10. His fit has no rows below CR 1.
  - **Attack bonus** is above the DMG table's at every CR (by 1, and by 2 at CR 2, 13 to 15 and 20). Against Edunn's fit it
    is equal at 9 of CR 1 to 20, 1 over at CR 5, and 1 or 2 under at the rest.
  - **Save bonus** is the tool's own: the DMG table has no such column. One bonus serves every save. How it was first
    derived wasn't recorded in the engine this table came from; it equals that engine's Monster Manual average
    Constitution save at CR 1/4 to 14 and is 1 under it at CR 17 and 20.
  - **Damage per round** hasn't been checked against the DMG table (the transcription leaves that column out). The fitted
    `damage_scale` multiplies it in any case, so its shape by CR matters more than its size.
- They attack with weapons: two attacks each (three from CR 8), each for an even share of the CR's damage, varied ±20%. A
  Critical Hit doubles the damage. They have no spells, no area attacks and no conditions of their own.
- `downed_pick` (0.15): on each attack, a character at 0 Hit Points is also a candidate target this share of the time. The
  monsters fight from within 5 feet, so a hit on one is a Critical Hit: two death-save failures.
- `damage_scale`: a multiplier on their damage, by level, fitted (`tools/fit_damage.py`) so the standard party (Fighter, Cleric,
  Rogue, Wizard) drops to 0 Hit Points about twice in a Moderate day. Without it the fights are too gentle to tell sturdy from fragile.
  **This calibration is homemade:** the target, about two drops a day, is this tool's own choice, not a D&D
  standard.
- Every monster's damage counts as Bludgeoning, Piercing or Slashing (so the Barbarian's Rage halves all of it).

## The day

- `fights` (2, 2, 2): the fights between rests (six fights, a Short Rest after the second and fourth). A Long Rest comes
  before each day.
- `short_rest_heal_to` (0.8): on a Short Rest a character spends Hit Point Dice until it is at this share of its maximum.
- After each fight, anyone at 0 Hit Points is back on their feet at 1. A dead character is brought back with Revivify between fights by
  any ally who has it and a 3rd-level slot (5th level and up).
- Initiative is one coin for the whole fight: half the time the monsters go first, otherwise the party does, and the two sides
  alternate from there.
- `days` (200) adventuring days a level, at each of the `seeds` (2024, 2025, 2026) for the dice. The same seeds and settings
  give the same verdict.

## The characters

- Every character has the same ability scores by level: its main ability modifier is +3 at 1st, +4 at 4th, +5 at 8th (two Ability
  Score Improvements into it, no feats). A magic weapon or spellcasting focus adds +1 at 8th, +2 at 14th, +3 at 18th, to attacks,
  damage and save DCs alike; magic armor adds +1 AC at 8th and +2 at 14th to classes that wear armor.
- Hit Points: the Hit Die's maximum at 1st, then its average, plus the Constitution modifier each level.
- Concentration: a character that takes damage (Temporary Hit Points' share included) and stays up makes a Constitution save
  (DC 10 or half the damage, 30 at most) or loses its Concentration spell; dropping to 0 ends it.
- What a class can't do here: anything about position (movement, cover from terrain, reach), anything outside combat, and any
  condition the engine doesn't track (it tracks sleeping, paralyzed, stunned, outlined, frightened and the next attack at
  Disadvantage).

## How each official class plays

Each class spends its resources by a fixed plan, written in its file's `POLICY` and summarized here. A homebrew class plays by the
plan in its own file, and the report quotes that plan.

| Class | Subclass | Role | How it plays |
|---|---|---|---|
| Barbarian | Berserker | front | Greatsword. Rages every fight while uses last; Reckless Attack from 2nd; Brutal Strike on the first attack from 9th; Frenzy, Retaliation, Intimidating Presence once a Long Rest. |
| Bard | Lore | support | Healing Word on the fallen; Bardic Inspiration to a companion, spent to turn a miss; a control spell in rounds 1-3 (Faerie Fire, Hypnotic Pattern from 5th, Hold Monster from 9th), else an area spell; Vicious Mockery; Cutting Words. |
| Cleric | Life | healer | Healing Word on the fallen; Preserve Life from 3rd; Heal from 11th; Spirit Guardians in rounds 1-2 from 5th; Sacred Flame. |
| Druid | Land | support | Healing Word on the fallen; Moonbeam, then Conjure Animals from 5th; an area spell in rounds 1-3 from 5th; Land's Aid; Starry Wisp; Natural Recovery; Nature's Sanctuary. |
| Fighter | Champion | front | Longsword and shield, Dueling. Action Surge in round 1 after each rest; Second Wind below 40%; Critical Hits on 19-20 from 3rd and 18-20 from 15th; Survivor from 18th. |
| Monk | Open Hand | striker | Flurry of Blows every turn and Stunning Strike on its first hit each turn while Focus Points last (keeping half for the second fight before a rest); Deflect Attacks; Wholeness of Body; Perfect Focus; Superior Defense; Quivering Palm. |
| Paladin | Devotion | front | Longsword and shield, Dueling. Divine Smite with its highest slot on a Critical Hit or in rounds 1-2; Lay on Hands to pick up the fallen; Radiant Strikes from 11th. |
| Ranger | Hunter | striker | Longbow, Archery. Hunter's Mark in rounds 1-2 every fight (free casts, then slots); Colossus Slayer; Superior Hunter's Prey; Relentless Hunter; Precise Hunter; Foe Slayer. |
| Rogue | Thief | striker | Rapier. Sneak Attack on every hit, with an ally beside the target; Steady Aim every turn for Advantage from 3rd; Uncanny Dodge on the first hit each round from 5th. |
| Sorcerer | Draconic | caster | Innate Sorcery in round 1; its highest slot on an area spell in rounds 1-2; Sorcerous Burst; Shield; Font of Magic for a 3rd-level slot when the slots run out; Elemental Affinity. |
| Warlock | Fiend | support | Fireball with a Pact slot in round 1 (5th+); Hex otherwise, keeping a slot for each later fight before a rest; Eldritch Blast with Agonizing Blast; Mystic Arcanum; Hurl Through Hell on its first Eldritch Blast hit; Dark One's Blessing from 3rd. |
| Wizard | Evoker | caster | Its highest slot on an area spell in rounds 1-2; Fire Bolt; Shield; Arcane Recovery; Potent Cantrip; Empowered Evocation. |

What the official classes leave out: anything a sim without a map or a story can't weigh (utility and exploration spells, social
features, ribbons), and some combat features too small or too situational to move a coarse check (for example the Fighter's
Indomitable, Evasion, the Fiend's Resilience). That is why the thresholds are wide.

## What counts as broken (homemade thresholds)

These numbers are this tool's own, not a published standard. They were set wide enough that each official class, judged
against the other eleven, passes at every level, and tight enough to flag the two planted broken classes in `tests/planted/`.
A level is flagged at a seed when any one of these is true there:

- `damage_high` (1.6): damage per round above this multiple of the strongest official class's at that level. Damage counts
  every point rolled, overkill included.
- `healing_high` (3) and `healing_floor` (3): healing per round above this multiple of the most healing official class's,
  and above a floor of Hit Points a round, so tiny numbers don't trip it. The line is wide because the Cleric is the only
  big healer among the twelve: judged against the other eleven, it out-heals the next best by up to about 2.5x (at 15th).
- `output_low` (0.4): damage plus healing per round below this multiple of the weakest official class's. Control (sleep,
  paralysis, Disadvantage) isn't counted as output, which is why the line is low: the Bard, which spends much of its magic on
  control, sits at about half the next weakest class's output at 7th to 9th.
- `drops_high` (2) and `drops_margin` (0.5): drops to 0 Hit Points per day above this multiple of the most-dropped official class's,
  and at least that margin more a day.

A level is **broken** when one line is crossed at every one of the `seeds`, and **borderline** when a line is crossed at some of
them but not all. One seed's 200 days leave enough luck in the drops a day that a class near that line lands on either side
of it, and a verdict that another seed would reverse says nothing about the class. The figures a report quotes are averages
over the seeds.

There is no "too tough" line: some official classes (the Barbarian, the Monk, the Fighter at high levels) almost never drop in
this engine, so "drops less than any official class" can't be told apart from "plays like a Barbarian".
