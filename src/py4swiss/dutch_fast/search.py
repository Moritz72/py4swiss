"""Search for the S2 transposition of a homogeneous bracket or remainder, see DirectBracket."""

from collections.abc import Callable

from py4swiss.common.color_preference import ColorPreferenceSide, ColorPreferenceStrength
from py4swiss.dutch.player import Player
from py4swiss.dutch_fast.conflicts import Conflicts
from py4swiss.dutch_fast.lookahead import Lookahead

WHITE, BLACK = ColorPreferenceSide.WHITE, ColorPreferenceSide.BLACK


class _ColorCount:
    """Colour preferences of the players in S1 and S2 which are still to be paired."""

    def __init__(self, s1: list[Player], s2: list[Player]) -> None:
        self._left_1, self._left_2 = (dict.fromkeys(ColorPreferenceSide, 0) for _ in range(2))
        self._mild_1, self._mild_2 = (dict.fromkeys(ColorPreferenceSide, 0) for _ in range(2))
        self._unpaired_2 = len(s2)
        self._topscorers = any(player.top_scorer for player in s1 + s2)

        for player in s1:
            self._add(player, self._left_1, self._mild_1, 1)
        for player in s2:
            self._add(player, self._left_2, self._mild_2, 1)

    @staticmethod
    def _add(
        player: Player, left: dict[ColorPreferenceSide, int], mild: dict[ColorPreferenceSide, int], change: int
    ) -> None:
        side = player.color_preference.side
        left[side] += change
        mild[side] += change * (player.color_preference.strength < ColorPreferenceStrength.STRONG)

    def update(self, player_1: Player, player_2: Player, change: int) -> None:
        """Remove a pair of players from S1 and S2 (change = -1) or add them back (change = 1)."""
        self._add(player_1, self._left_1, self._mild_1, change)
        self._add(player_2, self._left_2, self._mild_2, change)
        self._unpaired_2 += change

    def exceeds(self, budget: Conflicts) -> bool:
        """Check whether the players left must cause more conflicts than the budget allows."""
        total = strong = 0

        for side in (WHITE, BLACK):
            # Players of S1 who exceed the players of S2 with a compatible colour must be denied their preference.
            forced = max(0, self._left_1[side] - (self._unpaired_2 - self._left_2[side]))
            total += forced
            # Pairs of two absolute preferences would not count, but these only occur between topscorers.
            if not self._topscorers:
                strong += max(0, forced - self._mild_1[side] - self._mild_2[side])

        return total > budget.total or strong > budget.strong


class TranspositionSearch:
    """
    Depth-first search for the first transposition of S2 which stays within the conflict budget.

    Candidates are tried in the order of the pairer's preference, so the first success is its choice among all pairings
    without exchange. Every cut only removes branches which can not contain a success.
    """

    def __init__(
        self,
        players: list[Player],
        budget: Conflicts,
        *,
        is_clean: Callable[[Player, Player], bool],
        may_float: Callable[[Player], bool],
        can_float: Callable[[Player], bool],
        max_steps: int,
        use_lookahead: bool,
    ) -> None:
        """
        Set up the search.

        A pair has to be clean. A downfloater has to pass may_float, which is also used to cut off branches early, and
        then can_float. max_steps and use_lookahead only affect the running time and whether the search gives up, never
        which pairs are found.
        """
        half = len(players) // 2
        self._s1, self._s2 = players[:half], players[half:]
        self._has_downfloater = len(self._s2) > len(self._s1)
        self._is_clean = is_clean
        self._may_float = may_float
        self._can_float = can_float
        self._steps_left = max_steps

        self._budget = budget
        self._colors = _ColorCount(self._s1, self._s2)
        self._chosen: list[int] = []  # index in S2 of the partner of each S1 player paired so far
        self._used = [False] * len(self._s2)

        # Each S1 player needs a partner of their own, and a downfloater must be eligible to float.
        rows = half + self._has_downfloater
        self._lookahead = Lookahead(rows, len(self._s2), self._is_possible) if use_lookahead else None

    def _is_possible(self, row: int, column: int, budget: Conflicts) -> bool:
        """Check whether the S1 player of the row (or the downfloater) may still get the S2 player of the column."""
        if row == len(self._s1):
            return self._may_float(self._s2[column])

        player_1, player_2 = self._s1[row], self._s2[column]
        conflicts = Conflicts.of_pair(player_1, player_2)
        # Unlike in fits, only a budget which is used up rules a pair out.
        return (
            (not conflicts.total or budget.total > 0)
            and (not conflicts.strong or budget.strong > 0)
            and self._is_clean(player_1, player_2)
        )

    def _try_pair(self, column: int) -> bool:
        """Pair the next S1 player with the given S2 player, unless that can not lead to a success."""
        row = len(self._chosen)
        player_1, player_2 = self._s1[row], self._s2[column]
        conflicts = Conflicts.of_pair(player_1, player_2)

        if not conflicts.fits(self._budget) or not self._is_clean(player_1, player_2):
            return False

        self._steps_left -= 1
        budget = self._budget.minus(conflicts)
        self._colors.update(player_1, player_2, -1)
        self._used[column] = True

        if self._colors.exceeds(budget) or (
            self._lookahead is not None
            and not self._lookahead.choose(row, column, self._used, budget, self._budget, row + 1)
        ):
            self._colors.update(player_1, player_2, 1)
            self._used[column] = False
            return False

        self._chosen.append(column)
        self._budget = budget
        return True

    def _undo_pair(self) -> int:
        """Take back the latest pair and return the index of its S2 player."""
        column = self._chosen.pop()
        player_1, player_2 = self._s1[len(self._chosen)], self._s2[column]
        conflicts = Conflicts.of_pair(player_1, player_2)

        self._budget = Conflicts(self._budget.total + conflicts.total, self._budget.strong + conflicts.strong)
        self._colors.update(player_1, player_2, 1)
        self._used[column] = False
        return column

    @property
    def ran_out_of_steps(self) -> bool:
        """Whether the search gave up, so that it might still succeed with more steps or with the lookahead."""
        return self._steps_left < 0

    def _is_hopeless(self) -> bool:
        """Check for obvious reasons why there can be no success at all."""
        columns = range(len(self._s2))
        return self._colors.exceeds(self._budget) or not all(
            any(self._is_possible(row, column, self._budget) for column in columns) for row in range(len(self._s1))
        )

    def run(self) -> list[tuple[Player, Player]] | None:
        """Return the pairs of the first success, or None if there is none or the steps run out."""
        if self._is_hopeless():
            return None

        lookahead = self._lookahead
        if lookahead is not None:
            rows = range(len(lookahead.row_match))
            if not all(lookahead.augment(row, self._used, self._budget) for row in rows):
                return None

        start = 0  # first S2 index to try for the next S1 player

        # This is a loop instead of a recursion, as brackets can have thousands of players.
        while True:
            if len(self._chosen) < len(self._s1):
                first = max(start, self._used.index(False))  # skips the used players at the top of S2 quickly
                if any(not self._used[j] and self._try_pair(j) for j in range(first, len(self._s2))):
                    start = 0
                    continue
            elif not self._has_downfloater or self._can_float(self._s2[self._used.index(False)]):
                return [(player, self._s2[j]) for player, j in zip(self._s1, self._chosen, strict=True)]

            # Backtrack.
            self._steps_left -= 1
            if not self._chosen or self._steps_left < 0:
                return None
            start = self._undo_pair() + 1
