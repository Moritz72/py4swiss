from collections import defaultdict
from collections.abc import Sequence
from typing import Generic, TypeVar

from trfparse import ForbiddenGroup

from py4swiss.matching.absolute_criterion import AbsoluteCriterion
from py4swiss.matching.player_protocol import PlayerProtocol

P = TypeVar("P", bound=PlayerProtocol)


class PairingChecker(Generic[P]):
    """Checker for pairing eligibility."""

    def __init__(
        self, criteria: Sequence[AbsoluteCriterion[P]], forbidden_groups: list[ForbiddenGroup], round_number: int
    ) -> None:
        """Build a structure for fast forbidden groups lookup."""
        self._criteria = criteria
        self._groups: defaultdict[int, set[int]] = defaultdict(set)

        for group_id, group in enumerate(forbidden_groups):
            if group.first_round is not None and round_number < group.first_round:
                continue
            if group.last_round is not None and round_number > group.last_round:
                continue
            for player_id in group.numbers:
                self._groups[player_id].add(group_id)

    def is_allowed(self, player_1: P, player_2: P) -> bool:
        """Check whether the given players are allowed to be paired together."""
        if any(not criterion.evaluate(player_1, player_2) for criterion in self._criteria):
            return False

        groups_1 = self._groups.get(player_1.id)
        groups_2 = self._groups.get(player_2.id)
        return groups_1 is None or groups_2 is None or groups_1.isdisjoint(groups_2)
