from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C10:
    """
    Implementation of the quality criterion C.10.

    FIDE handbook: "2.4 Quality Criteria | 2.4.5"
    Minimise the number of topscorers or topscorers' opponents who get a colour difference higher than +2 or lower than
    -2.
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
        """Return a weight of 1, unless a player would end up with a colour difference of more than 2."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        # Since a color difference of +2 or -2 implies a color preference side of that color, a difference higher than
        # +2 or lower than -2 can be prevented, if and only if the color preference sides do not match. Thus, with this
        # choice of weight, the maximum round pairing weight sum will minimize the number of pairs for which this
        # occurs.
        topscorer = player_1.top_scorer or player_2.top_scorer
        at_least_2 = abs(player_1.color_difference) > 1 and abs(player_2.color_difference) > 1
        conflict = player_1.color_preference.side == player_2.color_preference.side
        weight |= int(not (topscorer and at_least_2 and conflict))

        return weight
