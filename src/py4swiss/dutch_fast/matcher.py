"""Matching of a bracket without the players far below, see Engine."""

import contextlib
from collections.abc import Sequence

import typing_extensions

from py4swiss.common import PairingError
from py4swiss.dutch.pairer import Pairer
from py4swiss.dutch.player import Player
from py4swiss.dynamicuint import DynamicUint
from py4swiss.matching import Matcher


class OpenMatcher(Matcher[Player]):
    """A matcher which may leave players unpaired. It has to be given the quality criteria without C.5."""

    @typing_extensions.override
    def set_up_bracket(self, players: list[Player], frozen: Sequence[Player]) -> None:
        # Unpaired players are fine here. This is raised after the matching has been computed.
        with contextlib.suppress(PairingError):
            super().set_up_bracket(players, frozen)

    @typing_extensions.override
    def _get_weight(self, player_1: Player, player_2: Player) -> DynamicUint:
        # No leading pair count and no C.5: leaving a player unpaired costs nothing beyond the criteria themselves.
        weight = self._max_weight & 0
        for criterion in self._quality_criteria:
            weight = criterion.add_weight(player_1, player_2, weight)
        weight <<= self._extra_bits
        return weight


class OpenPairer(Pairer):
    """A pairer which copes with unpaired residents."""

    @typing_extensions.override
    def _has_resident_match(self, player: Player) -> bool:
        # An unpaired player is matched with themselves.
        return self._matcher.matching[player] != player and super()._has_resident_match(player)
