from typing import Generic, Protocol, TypeVar

from py4swiss.dynamicuint import DynamicUint
from py4swiss.matching.player_protocol import PlayerProtocol

P = TypeVar("P", bound=PlayerProtocol)


class ByeCriterion(Protocol, Generic[P]):
    """Protocol for bye criteria."""

    shift: int

    def add_weight(self, player: P, weight: DynamicUint) -> DynamicUint:
        """Shift the given weight by the criterion's shift, add the criterion's components and return it."""
