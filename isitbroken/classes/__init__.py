"""The 12 SRD 5.2 classes: the reference every judged class is measured against."""
from . import barbarian, bard, cleric, druid, fighter, monk, paladin, ranger, rogue, sorcerer, warlock, wizard

OFFICIAL = {mod.CLASS.name: mod.CLASS() for mod in (barbarian, bard, cleric, druid, fighter, monk, paladin, ranger, rogue, sorcerer, warlock, wizard)}
