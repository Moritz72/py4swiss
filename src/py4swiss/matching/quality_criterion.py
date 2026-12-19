from typing import Generic, Protocol, TypeVar

from py4swiss.dynamicuint import DynamicUint
from py4swiss.matching.player_protocol import PlayerProtocol

P = TypeVar("P", bound=PlayerProtocol)


class QualityCriterion(Protocol, Generic[P]):
    """Protocol for quality criteria."""

    shift: int

    def get_weight(self, player_1: P, player_2: P, zero: DynamicUint) -> DynamicUint:
        """Return the criterion weight for the given players."""
