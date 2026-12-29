"""Cut off searches which can not be finished, by keeping a matching of the players still to be paired."""

from collections.abc import Callable


class Lookahead:
    """
    A matching of the rows still to be paired to the columns still free, repaired after each choice of the search.

    If there is no such matching, the search can not succeed, so this never changes its result.
    """

    def __init__(self, rows: int, columns: int, is_edge: Callable[[int, int, bool, bool], bool]) -> None:
        """Set up an empty matching. The edge test also receives whether conflicts are still within the budgets."""
        self._is_edge = is_edge
        self._columns = columns
        self.row_match = [-1] * rows
        self.column_match = [-1] * columns

    def augment(self, source: int, used: list[bool], conflicts: bool, strong: bool) -> bool:
        """Find an augmenting path from the given unmatched row, by breadth-first search."""
        # A free column next to the source is the common case and needs no search.
        for j in range(self._columns):
            if self.column_match[j] == -1 and not used[j] and self._is_edge(source, j, conflicts, strong):
                self.row_match[source], self.column_match[j] = j, source
                return True

        parent = [-1] * self._columns
        remaining = [j for j in range(self._columns) if not used[j]]
        queue = [source]

        for row in queue:
            unvisited = []
            for j in remaining:
                if not self._is_edge(row, j, conflicts, strong):
                    unvisited.append(j)
                    continue
                parent[j] = row
                if self.column_match[j] == -1:
                    while j != -1:
                        row = parent[j]
                        self.column_match[j] = row
                        self.row_match[row], j = j, self.row_match[row]
                    return True
                queue.append(self.column_match[j])
            remaining = unvisited

        # By Hall's theorem, the rows reached here have too few columns between them, so no complete matching exists.
        return False

    def choose(self, row: int, column: int, used: list[bool], conflicts: bool, strong: bool, first: int) -> bool:
        """
        Fix the pair and repair the matching of all rows from the given first one on.

        The column has to be marked as used already. If the matching can not be repaired, nothing is changed.
        """
        saved = self.row_match.copy(), self.column_match.copy()
        other, previous = self.column_match[column], self.row_match[row]
        if previous != -1:
            self.column_match[previous] = -1
        if other != -1:
            self.row_match[other] = -1
        self.row_match[row], self.column_match[column] = column, row

        # A spent budget may have made edges of the matching invalid.
        broken = []
        for i in range(first, len(self.row_match)):
            j = self.row_match[i]
            if j == -1:
                broken.append(i)
            elif not (conflicts and strong) and not self._is_edge(i, j, conflicts, strong):
                self.row_match[i] = self.column_match[j] = -1
                broken.append(i)

        if all(self.augment(i, used, conflicts, strong) for i in broken):
            return True
        self.row_match, self.column_match = saved
        return False
