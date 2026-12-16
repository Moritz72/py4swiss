from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.common import ColorPreferenceStrength
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C11:
    """
    Implementation of the quality criterion C.11.

    FIDE handbook: "2.4 Quality Criteria | 2.4.6"
    Minimise the number of topscorers or topscorers' opponents who get the same colour three times in a row.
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
        """Return a weight of 1, unless a player would get the same colour three times in a row."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        same_preference = player_1.color_preference.side == player_2.color_preference.side
        both_absolute = (
            player_1.color_preference.strength == ColorPreferenceStrength.ABSOLUTE
            and player_2.color_preference.strength == ColorPreferenceStrength.ABSOLUTE
        )
        difference_1 = abs(player_1.color_difference)
        difference_2 = abs(player_2.color_difference)

        # A player with the smaller colour difference is denied their preference.
        # If both players have a colour double, a third consecutive colour is unavoidable, even when their colour
        # differences are equal.
        third_color = (
            same_preference
            and both_absolute
            and (
                (player_1.color_double and player_2.color_double)
                or (player_1.color_double and difference_1 < difference_2)
                or (player_2.color_double and difference_2 < difference_1)
            )
        )
        weight |= int(not third_color)

        return weight
