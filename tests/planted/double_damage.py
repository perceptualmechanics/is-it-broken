"""Planted broken class: the official Barbarian, but every point of damage it deals is doubled from 5th level on.
The proof expects it flagged for damage at every level from 5 to 20 and at no level before."""
from isitbroken.classes.barbarian import Barbarian


class _Doubled:
    """The fight as this class sees it: every hit it lands deals twice the damage."""
    def __init__(self, f): self._f = f
    def __getattr__(self, k): return getattr(self._f, k)
    def hit(self, src, m, amt): self._f.hit(src, m, 2 * amt)
    def area(self, src, dmg, k, dc, half=True): self._f.area(src, 2 * dmg, k, dc, half)


class DoubleDamage(Barbarian):
    name = 'Planted: double damage from 5th'

    def turn(self, pc, f): super().turn(pc, _Doubled(f) if f.L >= 5 else f)
    def take_damage(self, pc, f, dmg): return super().take_damage(pc, _Doubled(f) if f.L >= 5 else f, dmg)


CLASS = DoubleDamage
