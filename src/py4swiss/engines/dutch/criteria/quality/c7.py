from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C7:
    """
    Implementation of the quality criterion C.7.

    FIDE handbook: "2.4 Quality Criteria | 2.4.2"
    Minimise the scores (taken in descending order) of the downfloaters.
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed to count the players of each score."""
        return bracket.score_total_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint, bracket: Bracket) -> DynamicUint:
        """Return a weight counting the score of the higher ranked player as paired."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        weight += (zero | 1) << bracket.score_bit_dict[player_1.points_with_acceleration]

        return weight
