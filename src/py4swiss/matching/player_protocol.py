from typing import Protocol

import typing_extensions


class PlayerProtocol(Protocol):
    """Protocol representing a player to be paired."""

    id: int

    @property
    def role(self) -> int:
        """Return the player role."""

    @typing_extensions.override
    def __hash__(self) -> int:
        """Return a hash."""
