from py4swiss.engines.dutch.criteria.absolute.c1 import C1
from py4swiss.engines.dutch.criteria.absolute.c2 import C2
from py4swiss.engines.dutch.criteria.absolute.c3 import C3
from py4swiss.engines.dutch.player import Player


def is_allowed_pair(player_1: Player, player_2: Player, forbidden_pairs: set[tuple[int, int]]) -> bool:
    """Check whether the given players are allowed to be paired together."""
    if bool({(player_1.id, player_2.id), (player_2.id, player_1.id)} & forbidden_pairs):
        return False
    return C1.evaluate(player_1, player_2) and C3.evaluate(player_1, player_2)


__all__ = ["C1", "C2", "C3", "is_allowed_pair"]
