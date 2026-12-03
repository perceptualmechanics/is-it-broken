"""Not part of the pass/fail proof: the official Fighter with its damage doubled from 5th. Reported as a data point on how
coarse the tool is (the official classes already differ by up to about 1.5x in damage at some levels)."""
from isitbroken.classes.fighter import Fighter


class _Doubled:
    def __init__(self, f): self._f = f
    def __getattr__(self, k): return getattr(self._f, k)
    def hit(self, src, m, amt): self._f.hit(src, m, 2 * amt)


class DoubleFighter(Fighter):
    name = 'Data point: a Fighter with double damage from 5th'

    def turn(self, pc, f): super().turn(pc, _Doubled(f) if f.L >= 5 else f)


CLASS = DoubleFighter
