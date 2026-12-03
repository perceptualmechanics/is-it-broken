"""Spells several classes share."""

# The leveled area spell by slot level: (dice, die, creatures caught on average).
# Burning Hands / Shatter, Fireball, Fireball upcast, Cone of Cold, Chain Lightning-scale, ..., Meteor Swarm.
AOE = {1: (3, 6, 2), 2: (3, 8, 2), 3: (8, 6, 2.5), 4: (9, 6, 2.5), 5: (8, 8, 2.5), 6: (10, 8, 4), 7: (11, 8, 4), 8: (12, 6, 4), 9: (40, 6, 4)}


def area_spell(f, pc, lvl, bonus=0, dc=None):
    """Cast the area spell of slot level lvl from AOE."""
    n, s, tg = AOE[lvl]
    k = min(len(f.enemies()), f.k_targets(tg))
    f.area(pc, f.d(n, s) + bonus, k, dc or pc.dc)


def shield(f, pc, a):
    """Shield (1st-level slot, a Reaction): +5 AC against the attack that would hit."""
    if not pc.react and pc.slots and pc.slots[0] > 0 and a.roll + a.m['atk'] < a.ac + 5:
        pc.slots[0] -= 1; pc.react = True; a.hit = False


def hypnotic_pattern(f, pc, k=3):
    """Hypnotic Pattern (3rd-level slot, Concentration): the k most dangerous creatures save or are Incapacitated until damaged."""
    f.concentrate(pc, 'hypnotic pattern')
    for m in f.biggest(k):
        if not f.save(m, pc.dc): m['hypno'] = pc
