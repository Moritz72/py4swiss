from typing import Generic, Protocol, TypeVar

from py4swiss.dynamicuint import DynamicUint
from py4swiss.engines.matching.player_protocol import PlayerProtocol
from py4swiss.engines.matching.state_protocol import StateProtocol

P = TypeVar("P", bound=PlayerProtocol)
S = TypeVar("S", bound=StateProtocol)


class QualityCriterion(Protocol, Generic[P, S]):
    """Protocol for quality criteria."""

    @classmethod
    def get_shift(cls, state: S) -> int:
        """Return the number of bits are needed to hold the maximum round pairing weight sum of the given state."""

    @classmethod
    def get_weight(cls, player_1: P, player_2: P, zero: DynamicUint, state: S) -> DynamicUint:
        """Return the criterion weight for the given players and state."""
