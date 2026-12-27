from py4swiss.dutch.player import Player
from py4swiss.dynamicuint import DynamicUint


class B5:
    """
    Implementation of C.5.

    FIDE handbook: "2.3 PAB Criterion | 2.3.1"
    Minimise the score of the assignee of the pairing-allocated-bye.
    """

    def __init__(self, players: list[Player]) -> None:
        """Initialize the instance."""
        # Since only one player can be paired with the bye at the same time, the sum can never be larger than the
        # largest individual weight.
        points_set = {player.points_with_acceleration for player in players}
        self.shift = len(points_set).bit_length()
        self._points_dict = {value: rank + 1 for rank, value in enumerate(sorted(points_set, reverse=True))}

    def add_weight(self, player: Player, weight: DynamicUint) -> DynamicUint:
        """Return a weight depending on the score group of the given player."""
        weight <<= self.shift
        weight |= self._points_dict[player.points_with_acceleration]
        return weight


class B6:
    """
    Implementation of C.6 for the highest scoring group in particular.

    FIDE handbook: "2.4 Quality Criteria | 2.4.1"
    Minimise the number of downfloaters (equivalent to: maximise the number of pairs).

    Taken together with C.5, this is sufficient to determine the score of the single downfloater bye assignee, if
    present. For lower scoring groups C.8 already guarantess maximizing the number of pairs in the following scoring
    group beforehand.
    """

    def __init__(self, players: list[Player]) -> None:
        """Initialize the instance."""
        top_score = players[0].points_with_acceleration if players else 0
        self.shift = sum(1 for player in players if player.points_with_acceleration == top_score).bit_length()
        self._top_score = top_score

    def add_weight(self, player: Player, weight: DynamicUint) -> DynamicUint:  # noqa: ARG002
        """Return a weight depending on the number of games played by the given player."""
        # The actual weight value needs to be assigned to the weight between players instead of the weight with the bye.
        weight <<= self.shift
        return weight

    def add_player_weight(self, player_1: Player, player_2: Player, weight: DynamicUint) -> DynamicUint:  # noqa: ARG002
        """Add 1 to the given weight, if the lower ranked player is in the highest scoring group, and return it."""
        if player_2.points_with_acceleration < self._top_score:
            return weight

        weight += 1

        return weight
