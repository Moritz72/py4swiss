"""Fast proof that a set of unpaired players can still be paired completely."""

from collections.abc import Sequence

from py4swiss.dutch.player import Player
from py4swiss.matching import PairingChecker


class CompletionWitness:
    """
    Looks for one complete pairing of the given players.

    Success proves that the round pairing can be completed. Failure proves nothing, so the caller has to fall back to an
    exact method. All players are expected to be sorted by rank.
    """

    def __init__(self, pairing_checker: PairingChecker[Player], bye_eligible: set[Player]) -> None:
        """Set up a new completion witness."""
        self._checker = pairing_checker
        self.bye_eligible = bye_eligible

    def is_allowed(self, player_1: Player, player_2: Player) -> bool:
        """Check whether the two players may be paired."""
        if player_1 < player_2:
            player_1, player_2 = player_2, player_1
        return self._checker.is_allowed(player_1, player_2)

    def _match(self, players: Sequence[Player]) -> tuple[list[tuple[Player, Player]], list[Player]]:
        """Pair greedily from the bottom and repair dead ends by splitting up one earlier pair."""
        unpaired = list(players)
        pairs: list[tuple[Player, Player]] = []
        stuck: list[Player] = []

        while unpaired:
            player = unpaired.pop()
            for i in range(len(unpaired) - 1, -1, -1):
                if self.is_allowed(unpaired[i], player):
                    pairs.append((unpaired.pop(i), player))
                    break
            else:
                stuck.append(player)

        i = 0
        while i < len(stuck):
            for j in range(i + 1, len(stuck)):
                if self._repair(pairs, stuck[i], stuck[j]):
                    del stuck[j], stuck[i]
                    break
            else:
                i += 1

        return pairs, stuck

    def _repair(self, pairs: list[tuple[Player, Player]], u: Player, v: Player) -> bool:
        """Replace one pair (a, b) by (u, a) and (v, b)."""
        for k, (a, b) in enumerate(pairs):
            for x, y in ((a, b), (b, a)):
                if self.is_allowed(u, x) and self.is_allowed(v, y):
                    pairs[k] = (u, x)
                    pairs.append((v, y))
                    return True
        return False

    def complete(self, players: Sequence[Player], next_group: Sequence[Player] = ()) -> bool:
        """
        Check for a complete pairing of the players, with at most one of them receiving the bye.

        If a next score group is given, as many of its players as parity allows must be paired among themselves.
        """
        # True is only returned after actually pairing everyone, so it is a proof.
        if next_group:
            _, left = self._match(next_group)
            if len(left) > len(next_group) % 2:
                return False
            members = set(next_group)
            keep = set(left)
            players = [player for player in players if player not in members or player in keep]

        if len(players) % 2 == 0:
            return not self._match(players)[1]

        eligible = [player for player in reversed(players) if player in self.bye_eligible]
        return any(not self._match([p for p in players if p != bye])[1] for bye in eligible[:4])
