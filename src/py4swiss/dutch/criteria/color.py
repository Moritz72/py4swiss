from trfparse import Color

from py4swiss.common.color_preference import ColorPreferenceSide, ColorPreferenceStrength
from py4swiss.dutch.player import Player


class E1:
    """
    Implementation of the color criterion E.1.

    FIDE handbook: "5 Colour Allocation Rules | 5.2.1"
    Grant both colour preferences.
    """

    def evaluate(self, player_1: Player, player_2: Player) -> ColorPreferenceSide:
        """
        Grant both color preferences, if possible.

        This is the case if and only if the given players have opposing color preference sides. Otherwise, the criterion
        is not conclusive.
        """
        exists = player_1.color_preference.side and player_2.color_preference.side
        no_conflict = player_1.color_preference.side != player_2.color_preference.side

        if exists and no_conflict:
            return player_1.color_preference.side

        return ColorPreferenceSide.NONE


class E2:
    """
    Implementation of the color criterion E.2.

    FIDE handbook: "5 Colour Allocation rules | 5.2.2"
    Grant the stronger colour preference (see Article 1.7). If both are absolute (topscorers, see Article 1.8) grant the
    wider colour difference (see Article 1.6).
    """

    def evaluate(self, player_1: Player, player_2: Player) -> ColorPreferenceSide:
        """
        Grant the stronger color preference.

        If there is a difference in strength between the given players grant the stonger one. Otherwise, if the color
        preference strength is absolute, grant the one with the bigger difference between games with the white and black
        pieces, if they are not the same. If none of the above applies, the criterion is not conclusive.
        """
        is_same_strength = player_1.color_preference.strength == player_2.color_preference.strength
        is_same_difference = abs(player_1.color_difference) == abs(player_2.color_difference)
        is_absolute = all(p.color_preference.strength == ColorPreferenceStrength.ABSOLUTE for p in (player_1, player_2))

        if not is_same_strength:
            if player_1.color_preference.strength > player_2.color_preference.strength:
                return player_1.color_preference.side
            return player_2.color_preference.side.get_opposite()

        if is_absolute and not is_same_difference:
            if abs(player_1.color_difference) > abs(player_2.color_difference):
                return player_1.color_preference.side
            return player_2.color_preference.side.get_opposite()

        return ColorPreferenceSide.NONE


class E3:
    """
    Implementation of the color criterion E.3.

    FIDE handbook: "5 Colour Allocation rules | 5.2.3"
    Alternate the colours to the most recent time in which one player had White and the other Black.
    """

    def evaluate(self, player_1: Player, player_2: Player) -> ColorPreferenceSide:
        """
        Alternate the colors relative to the most recent time when the players had opposing piece colors.

        For this purpose any unplayed rounds are ignored for both players. If this never occurs the criterion is not
        conclusive.
        """
        for color_1, color_2 in zip(player_1.colors[::-1], player_2.colors[::-1], strict=False):
            if color_1 != color_2:
                if color_1:
                    return ColorPreferenceSide.BLACK
                return ColorPreferenceSide.WHITE

        return ColorPreferenceSide.NONE


class E4:
    """
    Implementation of the color criterion E.4.

    FIDE handbook: "5 Colour Allocation rules | 5.2.4"
    Grant the colour preference of the higher ranked player (see Article 1.2).
    """

    def evaluate(self, player_1: Player, player_2: Player) -> ColorPreferenceSide:
        """
        Grant the color preference of the player with the higher rank.

        If they do not have one, this criterion is not conclusive.
        """
        if player_1 > player_2 and bool(player_1.color_preference.side):
            return player_1.color_preference.side

        # This method is only ever used with player_1 being the higher ranked player. Thus, the following is not
        # necessary for test coverage.
        if player_2 > player_1 and bool(player_2.color_preference.side):  # pragma: no cover
            return player_2.color_preference.side.get_opposite()

        return ColorPreferenceSide.NONE


class E5:
    """
    Implementation of the color criterion E.5.

    FIDE handbook: "5 Colour Allocation rules | 5.2.5"
    If the higher ranked player has an odd TPN (see Article 1.1), give them the initial-colour; otherwise, give them the
    opposite colour.
    """

    def __init__(self, initial_color: Color) -> None:
        """Initialize the instance."""
        self._initial_color = initial_color

    def evaluate(self, player_1: Player, player_2: Player) -> ColorPreferenceSide:
        """
        Assign colors based on the pairing number of the higher ranked player.

        If the higher ranked player has an odd pairing number given the white pieces to the higher ranked player.
        Otherwise, give the black pieces to the higher ranked player. Note that the handling of the initial color needs
        to be handled separately.
        """
        swap_side = self._initial_color == Color.BLACK

        # This method is only ever used with player_1 being the higher ranked player. Thus, the following is not
        # necessary for test coverage.
        if player_2 > player_1:  # pragma: no cover
            player_1, player_2 = player_2, player_1
            swap_side = not swap_side

        side = ColorPreferenceSide.WHITE if bool(player_1.number % 2) else ColorPreferenceSide.BLACK

        if swap_side:
            side = side.get_opposite()

        return side
