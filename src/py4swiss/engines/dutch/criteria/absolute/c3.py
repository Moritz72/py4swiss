from py4swiss.engines.common import ColorPreferenceStrength
from py4swiss.engines.dutch.player import Player


class C3:
    """
    Implementation of the absolute criterion C.3.

    FIDE handbook: "2 Pairing Criteria | Absolute Criteria | 2.1.3"
    Non-topscorers (see Article 1.8) with the same absolute colour preference (see Article 1.7.1) shall not meet (see
    the Basic Rules for Swiss, Articles 6 and 7).
    """

    @classmethod
    def evaluate(cls, player_1: Player, player_2: Player) -> bool:
        """
        Check whether any of the three conditions hold for the given players.

        Case 1: At least one of the players is a top scorer
        Case 2: The players do not share the same colour preference side
        Case 3: Either player does not have an absolute colour preference
        """
        topscorer = player_1.top_scorer or player_2.top_scorer
        same_preference = player_1.color_preference.side == player_2.color_preference.side
        absolute_1 = player_1.color_preference.strength == ColorPreferenceStrength.ABSOLUTE
        absolute_2 = player_2.color_preference.strength == ColorPreferenceStrength.ABSOLUTE
        return topscorer or not same_preference or not absolute_1 or not absolute_2
