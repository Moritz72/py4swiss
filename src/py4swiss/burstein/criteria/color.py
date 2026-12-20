from trfparse import Color

from py4swiss.burstein.player import Player
from py4swiss.common import ColorPreferenceSide


class E1:
    """
    Implementation of the color criterion E.1.

    FIDE handbook: "5. Colour Allocation rules | 5.2 | 5.2.1"
    When both players have yet to play a game, if the higher ranked player (i.e. the player who has more points or, when
    points are equal, has a smaller TPN) has an odd TPN, give them the initial-colour; otherwise, give them the opposite
    colour.
    """

    def __init__(self, initial_color: Color) -> None:
        """Initialize the instance."""
        self._initial_color = initial_color

    def evaluate(self, player_1: Player, player_2: Player) -> ColorPreferenceSide:
        """
        Assign colors based on the pairing number of the higher ranked player.

        If the higher ranked player has an odd pairing number given them the initial color. Otherwise, give the intial
        color to the other player. However, this criterion only applies if the given players has yet to play a game.
        """
        if bool(player_1.opponents) or bool(player_2.opponents):
            return ColorPreferenceSide.NONE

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


class E2:
    """
    Implementation of the color criterion E.2.

    FIDE handbook: "5. Colour Allocation rules | 5.2 | 5.2.2"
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


class E3:
    """
    Implementation of the color criterion E.3.

    FIDE handbook: "5. Colour Allocation rules | 5.2 | 5.2.3"
    Grant the stronger colour preference.
    """

    def evaluate(self, player_1: Player, player_2: Player) -> ColorPreferenceSide:
        """
        Grant the stronger color preference.

        If there is a difference in strength between the given players grant the stonger one. Otherwise, the criterion
        is not conclusive.
        """
        is_same_strength = player_1.color_preference.strength == player_2.color_preference.strength

        if not is_same_strength:
            if player_1.color_preference.strength > player_2.color_preference.strength:
                return player_1.color_preference.side
            return player_2.color_preference.side.get_opposite()

        return ColorPreferenceSide.NONE


class E4:
    """
    Implementation of the color criterion E.4.

    FIDE handbook: "5. Colour Allocation rules | 5.2 | 5.2.4"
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


class E5:
    """
    Implementation of the color criterion E.5.

    FIDE handbook: "5. Colour Allocation rules | 5.2 | 5.2.5"
    Grant the colour preference of the higher ranked player (see Article 1.8).
    """

    def evaluate(self, player_1: Player, player_2: Player) -> ColorPreferenceSide:
        """Grant the color preference of the player with the higher rank."""
        if player_1 > player_2 and bool(player_1.color_preference.side):
            return player_1.color_preference.side

        # This method is only ever used with player_1 being the higher ranked player. Thus, the following is not
        # necessary for test coverage.
        if player_2 > player_1 and bool(player_2.color_preference.side):  # pragma: no cover
            return player_2.color_preference.side.get_opposite()

        # The higher ranked player must have a color preference, since E1 would have been conclsuive otherwise.
        error_message = "Unreachable code"  # pragma: no cover
        raise AssertionError(error_message)  # pragma: no cover
