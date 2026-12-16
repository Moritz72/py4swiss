from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.dutch.bracket import Bracket
from py4swiss.engines.dutch.player import Player


class C5:
    """
    Implementation of the quality criterion C.5.

    FIDE handbook: "2.3 PAB Criterion | 2.3.1"
    Minimise the score of the assignee of the pairing-allocated-bye.
    """

    @classmethod
    def get_shift(cls, bracket: Bracket) -> int:
        """Return the number of bits needed for the weight sum of any round pairing."""
        return bracket.total_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint, bracket: Bracket) -> DynamicUint:
        """Return a weight of 1 plus the number of given players which can not receive the pairing-allocated bye."""
        weight = DynamicUint(zero)

        # Any pair counts towards completing the round pairing. Additionally, pairing players who must not receive the
        # pairing-allocated bye is preferred, so that the unpaired player is a valid bye assignee.
        weight |= 1
        for player in (player_1, player_2):
            too_high = bracket.bye_score is not None and player.points_with_acceleration > bracket.bye_score
            weight += zero | int(player.bye_received or too_high)

        return weight
