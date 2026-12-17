from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.common import Float
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C16:
    """
    Implementation of the quality criterion C.16.

    FIDE handbook: "2.4 Quality Criteria | 2.4.11"
    Minimise the number of resident downfloaters who received a downfloat two rounds before.
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed for the weight sum of any round pairing."""
        if not bracket.two_rounds_played:
            return 0
        return bracket.bracket_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint, bracket: Bracket) -> DynamicUint:
        """
        Return the number of prevented repeated downfloats.

        This counts the given players who downfloated two rounds before and are prevented from being a resident
        downfloater by this pair.
        """
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not bracket.two_rounds_played:
            return weight

        # The higher ranked player only counts if they are a resident as well, i.e. if the scores are equal.
        both_residents = player_1.points_with_acceleration <= player_2.points_with_acceleration
        weight |= int(player_1.float_2 == Float.DOWN and both_residents) + int(player_2.float_2 == Float.DOWN)

        return weight
