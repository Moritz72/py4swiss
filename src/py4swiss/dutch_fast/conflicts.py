from typing import NamedTuple

from py4swiss.common.color_preference import ColorPreferenceSide, ColorPreferenceStrength
from py4swiss.dutch.player import Player


class Conflicts(NamedTuple):
    """
    Numbers of denied colour preferences, either caused by pairs or still allowed.

    Attributes:
        total (int): Pairs in which a colour preference is denied (C.12)
        strong (int): Pairs in which a strong colour preference is denied (C.13)

    """

    total: int
    strong: int

    @classmethod
    def of_pair(cls, player_1: Player, player_2: Player) -> "Conflicts":
        """Return the conflicts caused by pairing the two players."""
        side = player_1.color_preference.side
        if side != player_2.color_preference.side or side == ColorPreferenceSide.NONE:
            return _NONE
        weakest = min(player_1.color_preference.strength, player_2.color_preference.strength)
        return _STRONG if ColorPreferenceStrength.STRONG <= weakest < ColorPreferenceStrength.ABSOLUTE else _MILD

    def fits(self, budget: "Conflicts") -> bool:
        """Check whether these conflicts are within the given budget."""
        return self.total <= budget.total and self.strong <= budget.strong

    def minus(self, other: "Conflicts") -> "Conflicts":
        """Return what is left of this budget after the other conflicts."""
        return Conflicts(self.total - other.total, self.strong - other.strong)


# This is called very often, so the three possible results are only created once.
_NONE, _MILD, _STRONG = Conflicts(0, 0), Conflicts(1, 0), Conflicts(1, 1)
