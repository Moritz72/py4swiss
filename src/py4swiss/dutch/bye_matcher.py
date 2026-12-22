from collections.abc import Sequence

import typing_extensions

from py4swiss.dutch.criteria import bye
from py4swiss.dutch.player import Player
from py4swiss.dynamicuint import DynamicUint
from py4swiss.matching import AbsoluteCriterion, ByeCriterion, ByeMatcher as MatchingByeMatcher, PairingChecker


class ByeMatcher(MatchingByeMatcher[Player]):
    """A bye matcher with modified player weights."""

    def __init__(
        self,
        players: Sequence[Player],
        pairing_checker: PairingChecker[Player],
        eligibility: AbsoluteCriterion[Player],
        criteria: Sequence[ByeCriterion[Player]],
    ) -> None:
        """Initialize the instance."""
        self._player_criterion = bye.B6(list(players))
        self._top_score = players[0].points_with_acceleration if players else 0
        super().__init__(players, pairing_checker, eligibility, criteria)

    @typing_extensions.override
    def _get_player_weight(self, player_1: Player, player_2: Player) -> DynamicUint:
        """Return the weight between the two given players."""
        weight = self._max_weight & 0
        weight |= 1

        for criterion in self._criteria:
            weight <<= criterion.shift

        weight += self._player_criterion.get_player_weight(player_1, player_2, self._zero_weight)

        return weight

    def get_bye_score(self) -> int:
        """Return the score of the bye assignee."""
        matching = self._computer.get_matching()
        return self._players[matching[self._len]].points_with_acceleration

    def is_bye_only_downfloat(self) -> bool:
        """Check whether the only downfloater of the first bracket is going to receive the pairing-allocated bye."""
        matching = self._computer.get_matching()
        bye_score = self.get_bye_score()

        if bye_score < self._top_score:
            return False

        # Check whether all players in the highest bracket get paired only with each other or the bye.
        for i, j in enumerate(matching[: self._len]):
            if self._players[i].points_with_acceleration < self._top_score:
                continue

            if j < self._len and self._players[j].points_with_acceleration < self._top_score:
                return False

        return True
