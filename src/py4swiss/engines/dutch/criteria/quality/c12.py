from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C12:
    """
    Implementation of the quality criterion C.12.

    FIDE handbook: "2.4 Quality Criteria | 2.4.7"
    Minimise the number of players who do not get their colour preference.
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed for the weight sum of any round pairing."""
        return bracket.bracket_bits

    @classmethod
    def get_weight(
        cls,
        player_1: Player,
        player_2: Player,
        zero: DynamicUint,
        bracket: Bracket,  # noqa: ARG003
    ) -> DynamicUint:
        """Return a weight of 1, if the colour preferences of the given players are compatible."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        weight |= int(not player_1.color_preference.side.conflicts(player_2.color_preference.side))

        return weight
