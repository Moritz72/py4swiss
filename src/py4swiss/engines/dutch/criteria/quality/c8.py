from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C8:
    """
    Implementation of the quality criterion C.8.

    FIDE handbook: "2.4 Quality Criteria | 2.4.3"
    Choose the set of downfloaters so that in the following bracket every criterion from [C1] to [C7] (see Articles 2.1
    to 2.4.2) is complied with.
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed for the weight sum of any round pairing."""
        return bracket.bracket_bits + bracket.score_total_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint, bracket: Bracket) -> DynamicUint:
        """Return a weight for pairs within the next bracket, containing both their number and their scores."""
        weight = DynamicUint(zero)

        # Only pairings whose lower ranked player is in the next bracket count.
        if player_2.role != PlayerRole.LOWER:
            return weight

        weight |= 1
        weight <<= bracket.score_total_bits
        weight += (zero | 1) << bracket.score_bit_dict[player_1.points_with_acceleration]

        return weight
