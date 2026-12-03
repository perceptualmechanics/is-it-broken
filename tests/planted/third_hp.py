"""Planted broken class: the official Paladin with a third of its Hit Points at every level.
The proof expects it flagged as fragile."""
from isitbroken.classes.paladin import Paladin


class ThirdHP(Paladin):
    name = 'Planted: a third of the Hit Points'

    def setup(self, pc):
        super().setup(pc)
        pc.body.max = max(1, pc.body.max // 3); pc.body.hp = pc.body.max


CLASS = ThirdHP
