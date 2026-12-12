from typing import Generic, Protocol, TypeVar

from py4swiss.engines.matching.player_protocol import PlayerProtocol

P = TypeVar("P", bound=PlayerProtocol)


class AbsoluteCriterion(Protocol, Generic[P]):
    """Protocol for absolute criteria."""

    @classmethod
    def evaluate(cls, player_1: P, player_2: P) -> bool:
        """Check whether pairing the given players suffices the absolute criterion."""
