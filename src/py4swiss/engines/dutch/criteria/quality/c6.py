from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C6:
    """
    Implementation of the quality criterion C.6.

    FIDE handbook: "2.4 Quality Criteria | 2.4.1"
    Minimise the number of downfloaters (equivalent to: maximise the number of pairs).
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed for the weight sum of any round pairing."""
        return bracket.bracket_bits

    @classmethod
    def get_weight(
        cls,
        player_1: Player,  # noqa: ARG003
        player_2: Player,
        zero: DynamicUint,
        bracket: Bracket,  # noqa: ARG003
    ) -> DynamicUint:
        """Return a weight of 1, if both players are either MDPs or residents, else 0."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        weight |= 1

        return weight
