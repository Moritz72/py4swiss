from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.common import PairingError
from py4swiss.engines.dutch.criteria.absolute import C2, is_allowed_pair
from py4swiss.engines.dutch.player import Player
from py4swiss.matching_computer import ComputerDutchOptimality


class ByeMatcher:
    """
    A class used to check whether the round can be paired and to determine the score of the bye assignee.

    FIDE handbook: "2.3 PAB Criterion | 2.3.1"
    Minimise the score of the assignee of the pairing-allocated bye.

    Note that this only determines the score of the bye assignee, not the player themselves. The latter is a result of
    the pairing process of the brackets.
    """

    def __init__(self, players: list[Player], forbidden_pairs: set[tuple[int, int]]) -> None:
        """
        Set up a new matching computer.

        The included graph contains one vertex for each player and, if the number of players is odd, one for the
        pairing-allocated bye. The given players need to be sorted by rank in descending order.
        """
        self._players: list[Player] = players
        self._forbidden_pairs: set[tuple[int, int]] = forbidden_pairs

        self._len: int = len(players)
        self._odd: bool = bool(self._len % 2)
        self._top_score: int = players[0].points_with_acceleration if players else 0

        scores = sorted({player.points_with_acceleration for player in players})
        self._score_rank_dict: dict[int, int] = {score: len(scores) - i for i, score in enumerate(scores)}

        self._top_pair_bits: int = self._len.bit_length()
        self._score_bits: int = len(scores).bit_length()

        self._max_weight: DynamicUint = self._get_max_weight()
        self._zero_weight: DynamicUint = self._max_weight & 0

        self._computer: ComputerDutchOptimality = ComputerDutchOptimality(self._len + self._odd, self._max_weight)
        self._matching: list[int] = []
        self._set_up_computer()

    def _get_max_weight(self) -> DynamicUint:
        """Return an upper bound for weights."""
        max_weight = DynamicUint(1)

        # Margin for the matching routine.
        max_weight.shift_grow(1 + self._score_bits + self._top_pair_bits + 2)

        # Set all bits to 1.
        max_weight >>= 1
        max_weight -= (max_weight & 0) | 1

        return max_weight

    def _get_weight(self, score_rank: int, top_pair: bool) -> DynamicUint:  # noqa: FBT001
        """Return the weight of an edge, where existing edges always take precedence over the other parts."""
        weight = self._zero_weight | 1
        weight <<= self._score_bits
        weight |= score_rank
        weight <<= self._top_pair_bits
        weight |= int(top_pair)
        return weight

    def _set_up_computer(self) -> None:
        """Set up the vertices and edge weights and compute the matching."""
        for _ in range(self._len + self._odd):
            self._computer.add_vertex()

        for i, player_1 in enumerate(self._players):
            for j, player_2 in enumerate(self._players[i + 1 :], start=i + 1):
                if is_allowed_pair(player_1, player_2, self._forbidden_pairs):
                    top_pair = player_2.points_with_acceleration >= self._top_score
                    self._computer.set_edge_weight(i, j, self._get_weight(0, top_pair))

            # The lower the score of the player receiving the pairing-allocated bye, the higher the weight.
            if self._odd and C2.evaluate(player_1, player_1):
                score_rank = self._score_rank_dict[player_1.points_with_acceleration]
                self._computer.set_edge_weight(i, self._len, self._get_weight(score_rank, top_pair=False))

        self._computer.compute_matching()
        self._matching = list(self._computer.get_matching())

        # Check whether the round pairing can be completed.
        if any(i == j for i, j in enumerate(self._matching)):
            error_message = "Round can not be paired"
            raise PairingError(error_message)

    def get_bye_score(self) -> int | None:
        """Return the score of the bye assignee, or None, if there is no pairing-allocated bye."""
        if not self._odd:
            return None
        return self._players[self._matching[self._len]].points_with_acceleration

    def is_single_downfloater_bye_assignee(self) -> bool:
        """Check whether the only downfloater of the first bracket is going to receive the pairing-allocated bye."""
        bye_score = self.get_bye_score()

        if bye_score is None or bye_score < self._top_score:
            return False

        return all(
            j == self._len or self._players[j].points_with_acceleration >= self._top_score
            for i, j in enumerate(self._matching[: self._len])
            if self._players[i].points_with_acceleration >= self._top_score
        )
