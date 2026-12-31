"""Exchanges between S1 and S2 of a homogeneous bracket or remainder."""

from collections.abc import Iterator

from py4swiss.dutch.player import Player


def single_exchanges(players: list[Player]) -> Iterator[list[Player]]:
    """
    Return all ways to exchange one player of S1 with one of S2, best first (FIDE 4.3).

    The players have to be sorted by rank. Each result again consists of S1, the first half, followed by S2, both sorted
    by rank. The preference is for the smallest difference in rank numbers, then for moving the lowest ranked player out
    of S1.

    A pairing in which a player of S2 is ranked above their opponent in S1 is also possible under an earlier exchange
    (or none at all). So the first exchange with a success never contains such a pair.
    """
    half = len(players) // 2
    s1, s2 = players[:half], players[half:]

    for difference in range(1, len(players)):
        for i in range(half - 1, -1, -1):
            j = i + difference - half  # index in S2
            if 0 <= j < len(s2):
                yield [*s1[:i], *s1[i + 1 :], s2[j], s1[i], *s2[:j], *s2[j + 1 :]]
