from enum import StrEnum


class ColorToken(StrEnum):
    """Color in a round result of a player."""

    WHITE = "w"
    BLACK = "b"
    BYE_OR_NOT_PAIRED = "-"
