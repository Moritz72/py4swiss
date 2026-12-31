"""Cut off searches which can not be finished, by keeping a matching of the players still to be paired."""

from collections.abc import Callable

from py4swiss.dutch_fast.conflicts import Conflicts


class Lookahead:
    """
    A matching of the rows still to be paired to the columns still free, repaired after each choice of the search.

    If there is no such matching, the search can not succeed, so this never changes its result.
    """

    def __init__(self, rows: int, columns: int, is_edge: Callable[[int, int, Conflicts], bool]) -> None:
        """Set up an empty matching. The edge test also receives the remaining conflict budget."""
        self._is_edge = is_edge
        self._columns = columns
        self.row_match = [-1] * rows
        self.column_match = [-1] * columns

    def augment(self, source: int, used: list[bool], budget: Conflicts) -> bool:
        """Find an augmenting path from the given unmatched row, by breadth-first search."""
        # A free column next to the source is the common case and needs no search.
        for j in range(self._columns):
            if self.column_match[j] == -1 and not used[j] and self._is_edge(source, j, budget):
                self.row_match[source], self.column_match[j] = j, source
                return True

        parent = [-1] * self._columns
        remaining = [j for j in range(self._columns) if not used[j]]
        queue = [source]

        for row in queue:
            unvisited = []
            for j in remaining:
                if not self._is_edge(row, j, budget):
                    unvisited.append(j)
                    continue
                parent[j] = row
                if self.column_match[j] == -1:
                    self._flip_path(j, parent)
                    return True
                queue.append(self.column_match[j])
            remaining = unvisited

        # By Hall's theorem, the rows reached here have too few columns between them, so no complete matching exists.
        return False

    def _flip_path(self, column: int, parent: list[int]) -> None:
        """Swap matched and unmatched edges along the augmenting path ending in the column."""
        while column != -1:
            row = parent[column]
            previous: int = self.row_match[row]
            self.column_match[column], self.row_match[row] = row, column
            column = previous

    def choose(
        self, row: int, column: int, used: list[bool], budget: Conflicts, previous_budget: Conflicts, first: int
    ) -> bool:
        """
        Fix the pair and repair the matching of all rows from the given first one on.

        The column has to be marked as used already. If the matching can not be repaired, nothing is changed.
        """
        saved = self.row_match.copy(), self.column_match.copy()
        other, freed = self.column_match[column], self.row_match[row]
        if freed != -1:
            self.column_match[freed] = -1
        if other != -1:
            self.row_match[other] = -1
        self.row_match[row], self.column_match[column] = column, row

        # The matching was complete, so only the row which had the column can have lost its partner.
        broken = [other] if other not in (-1, row) else []

        # Edges only become invalid when a budget drops to zero. Before that, they were all checked against it.
        if any(new == 0 < old for new, old in zip(budget, previous_budget, strict=True)):
            for i in range(first, len(self.row_match)):
                j = self.row_match[i]
                if j != -1 and not self._is_edge(i, j, budget):
                    self.row_match[i] = self.column_match[j] = -1
                    broken.append(i)

        if all(self.augment(i, used, budget) for i in broken):
            return True
        self.row_match, self.column_match = saved
        return False
