from collections.abc import Sequence
from typing import Generic, TypeVar

from py4swiss.common import PairingError
from py4swiss.dynamicuint import DynamicUint
from py4swiss.matching.absolute_criterion import AbsoluteCriterion
from py4swiss.matching.bye_criterion import ByeCriterion
from py4swiss.matching.pairing_checker import PairingChecker
from py4swiss.matching.player_protocol import PlayerProtocol
from py4swiss.matching_computer import ComputerDutchOptimality

P = TypeVar("P", bound=PlayerProtocol)


class ByeMatcher(Generic[P]):
    """A class used to determine which player should receive the pairings allocated bye."""

    def __init__(
        self,
        players: Sequence[P],
        pairing_checker: PairingChecker[P],
        eligibility: AbsoluteCriterion[P],
        criteria: Sequence[ByeCriterion[P]],
    ) -> None:
        """
        Set up a new matching computer.

        The included graph contains exactly one vertex for each player as well as one for the pairing-allocated bye and
        edges with weights between them depending on whether they are allowed to be paired with each other or not.
        """
        self._players = players
        self._pairing_checker = pairing_checker
        self._eligibility = eligibility
        self._criteria = criteria

        self._max_weight = self._get_max_weight()
        self._zero_weight = self._max_weight & 0
        self._weights = [self._get_weight(player) for player in self._players]

        self._len = len(players)
        self._computer = ComputerDutchOptimality(self._len + 1, self._max_weight)
        self._index_dict_reverse = dict(enumerate(self._players))

        self._set_up_computer()

    def _get_max_weight(self) -> DynamicUint:
        """Return an upper bound for weights."""
        # Get upper bound for weights.
        weight = DynamicUint(1)

        # Bit for maximizing the number of pairs.
        weight.shift_grow(1)

        # Bits for quality criteria.
        for criterion in self._criteria:
            weight.shift_grow(criterion.shift)

        # Margin for the matching routine.
        weight.shift_grow(2)

        # Set all bits to 1.
        weight >>= 1
        weight -= (weight & 0) | 1

        return weight

    def _get_weight(self, player: P) -> DynamicUint:
        """Return a weight to determine the best choice for the pairing-allocated bye."""
        weight = self._max_weight & 0

        # Ensure ineligible do not reveice the pairing-allocated bye
        if not self._eligibility.evaluate(player, player):
            return weight

        # Give each edge a weight to maximize the number of matched pairs.
        weight |= 1

        # Add the individual bye criteria weights from most important to least important and shift in order to not
        # overwrite any previously set bits. The shift amount is such that, even for the sum of all weights of a given
        # round pairing, the values of a quality criterion with lower importance can not overflow to parts reserved for
        # a criterion with higher importance.
        for criterion in self._criteria:
            weight <<= criterion.shift
            weight += criterion.get_weight(player, self._zero_weight)

        return weight

    def _get_player_weight(self, player_1: P, player_2: P) -> DynamicUint:  # noqa: ARG002
        """Return the weight between the two given players."""
        return self._max_weight

    def _set_up_computer(self) -> None:
        """
        Configure the matching computer by setting up vertices and edge weights.

        Each vertex represents a player with the very last one representing the pairing-allocated bye.
        """
        for _ in range(self._len + 1):
            self._computer.add_vertex()

        # Maximize the number of pairs.
        for i, player_1 in enumerate(self._players):
            for j, player_2 in enumerate(self._players[i + 1 :]):
                if self._pairing_checker.is_allowed(player_1, player_2):
                    self._computer.set_edge_weight(i, i + j + 1, self._get_player_weight(player_1, player_2))

        for i in range(len(self._players)):
            self._computer.set_edge_weight(i, self._len, self._weights[i])

    def get_bye(self) -> P:
        """Choose the player to receive the pairing allocated bye."""
        self._computer.compute_matching()

        # Check whether the round pairing can be completed.
        if not all(i != j for i, j in enumerate(self._computer.get_matching())):
            error_message = "Round can not be paired."
            raise PairingError(error_message)

        # Incentivize giving the pairing-allocated bye to the lowest ranked player possible. See the "Pairer" class for
        # comparison.
        for i in range(self._len - 1, -1, -1):
            if not bool(self._weights[i]):
                continue

            self._computer.set_edge_weight(i, self._len, self._weights[i] + DynamicUint(1))
            self._computer.compute_matching()
            matching = self._computer.get_matching()

            if matching[i] == self._len:
                return self._index_dict_reverse[i]

            self._computer.set_edge_weight(i, self._len, self._weights[i])

        error_message = "Unreachable code reached"  # pragma: no cover
        raise AssertionError(error_message)  # pragma: no cover
