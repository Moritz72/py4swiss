from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player


class C9:
    """
    Implementation of the quality criterion C.9.

    FIDE handbook: "2.4 Quality Criteria | 2.4.4"
    Minimise the number of unplayed games of the assignee of the pairing-allocated-bye.

    This only applies, if the only downfloater of the bracket is going to receive the pairing-allocated bye.
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed for the weight sum of any round pairing."""
        return 2 * bracket.score_group_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint, bracket: Bracket) -> DynamicUint:
        """Return the sum of the ranks of the given players who could receive the pairing-allocated bye."""
        weight = DynamicUint(zero)

        if not bracket.single_downfloater_bye_assignee:
            return weight

        for player in (player_1, player_2):
            if player.points_with_acceleration == bracket.bye_score:
                # The fewer games a player has played, the higher their rank.
                weight += zero | bracket.unplayed_games_rank_dict[len(player.opponents)]

        return weight
