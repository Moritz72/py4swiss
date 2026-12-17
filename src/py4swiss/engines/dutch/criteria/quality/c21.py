from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.common import Float
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C21:
    """
    Implementation of the quality criterion C.21.

    FIDE handbook: "2.4 Quality Criteria | 2.4.16"
    Minimise the score differences (taken in descending order) of MDP opponents who received an upfloat two rounds
    before.
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed to count the players of each score."""
        if not bracket.two_rounds_played:
            return 0
        return bracket.score_total_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint, bracket: Bracket) -> DynamicUint:
        """
        Return a weight counting the score of the higher ranked player as paired.

        The weight is 0, if the pair makes an MDP opponent upfloat again after two rounds before.
        """
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not bracket.two_rounds_played:
            return weight

        upfloat = player_1.points_with_acceleration > player_2.points_with_acceleration
        if not (upfloat and player_2.float_2 == Float.UP):
            weight += (zero | 1) << bracket.score_bit_dict[player_1.points_with_acceleration]

        return weight
