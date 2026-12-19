from typing import Generic, Protocol, TypeVar

from py4swiss.common import ColorPreferenceSide
from py4swiss.matching.player_protocol import PlayerProtocol

P = TypeVar("P", bound=PlayerProtocol)


class ColorCriterion(Protocol, Generic[P]):
    """Protocol for color criteria."""

    def evaluate(self, player_1: P, player_2: P) -> ColorPreferenceSide:
        """
        Determine which of the given players should receive the white pieces.

        Note, however, that the criterion might not be conclusive for the given players.

        The returned value should be interpreted in the following way:
            - ColorPreferenceSide.WHITE: the former player should get the white pieces
            - ColorPreferenceSide.BLACK: the latter player should get the white pieces
            - ColorPreferenceSide.NONE: the criterion is not conclusive for the given players
        """
