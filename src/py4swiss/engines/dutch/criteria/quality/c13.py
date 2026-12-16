from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.common import ColorPreferenceStrength
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player, PlayerRole


class C13:
    """
    Implementation of the quality criterion C.13.

    FIDE handbook: "2.4 Quality Criteria | 2.4.8"
    Minimise the number of players who do not get their strong colour preference.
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
        """Return a weight of 1, unless one of the given players is denied a strong colour preference."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        # A strong colour preference can only be denied if both players have at least a strong preference for the same
        # colour. If both preferences are absolute, this criterion does not apply. Otherwise, at least one player has a
        # strong preference that cannot be granted.
        strength_1 = player_1.color_preference.strength
        strength_2 = player_2.color_preference.strength
        both_strong = min(strength_1, strength_2) >= ColorPreferenceStrength.STRONG
        both_absolute = min(strength_1, strength_2) == ColorPreferenceStrength.ABSOLUTE
        conflict = player_1.color_preference.side == player_2.color_preference.side
        weight |= int(not (both_strong and not both_absolute and conflict))

        return weight
