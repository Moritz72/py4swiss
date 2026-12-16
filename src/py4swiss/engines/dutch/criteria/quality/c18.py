from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.common import Float
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C18:
    """
    Implementation of the quality criterion C.18.

    FIDE handbook: "2.4 Quality Criteria | 2.4.13"
    Minimise the score differences (taken in descending order) of MDPs who received a downfloat the previous round.
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed to count the players of each score."""
        if not bracket.one_round_played:
            return 0
        return bracket.score_total_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint, bracket: Bracket) -> DynamicUint:
        """Return a weight counting the scores of the given players who downfloated the previous round as paired."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not bracket.one_round_played:
            return weight

        for player in (player_1, player_2):
            if player.float_1 == Float.DOWN:
                weight += (zero | 1) << bracket.score_bit_dict[player.points_with_acceleration]

        return weight
