"""
Construct the pairing of a bracket directly, without any weighted matching.

A candidate is only accepted if it provably is what the matching based procedure would return:

1. It reaches an upper bound of every quality criterion at once, so no pairing is better:
     - C.6, C.7: every moved-down player is paired with a resident and the maximum number of pairs is made.
     - C.8: without a downfloater, the next score group does not depend on the bracket. With one downfloater, it is
       paired into the next score group, and the rest of that group is paired as far as possible.
     - C.10, C.11: no pair is penalized.
     - C.12, C.13: the number of denied colour preferences equals the lower bound given by counting.
     - C.14 to C.21: no upfloat repeats an earlier one, and there is no recent downfloater among the floaters.
     - C.5 and completion: the players left over are shown to be pairable.
     - C.9: the bye assignee has as few unplayed games as possible.
2. It comes first in the order the pairer uses among equally good pairings: the best partner for each moved-down player
   in turn, then no exchange between S1 and S2, then the best S2 partner for each S1 player in turn. A moved-down
   player's partner is therefore never revised, since an exchange under an earlier choice would take precedence over a
   later one.

Whenever this can not be shown, None is returned and the bracket has to be paired by matching.
"""

from py4swiss.common import Float
from py4swiss.common.color_preference import ColorPreferenceSide, ColorPreferenceStrength
from py4swiss.dutch.player import Player
from py4swiss.dutch.state import BracketPlayers, State
from py4swiss.dutch_fast.completion import CompletionWitness
from py4swiss.dutch_fast.lookahead import Lookahead

WHITE, BLACK = ColorPreferenceSide.WHITE, ColorPreferenceSide.BLACK


class _UndecidedError(Exception):
    """A candidate could neither be accepted nor ruled out."""


class DirectBracket:
    """Direct construction of one bracket."""

    def __init__(
        self, state: State, players: BracketPlayers, unpaired: list[Player], witness: CompletionWitness
    ) -> None:
        """Set up the construction of the given bracket."""
        self._state = state
        self._mdps = players.mdp_list
        self._residents = players.resident_list
        self._next_group = players.lower_list
        self._unpaired = unpaired  # all players without a partner so far, sorted by rank
        self._witness = witness

        bracket = self._mdps + self._residents
        self._size = len(bracket)

        # C.12: at most one player of each pair can be denied their preference, so only the surplus is unavoidable.
        counts = {side: sum(p.color_preference.side == side for p in bracket) for side in (WHITE, BLACK)}
        # Both counts are lower bounds over all pairings of the bracket. A pairing reaching them can not be improved on.
        majority = max((WHITE, BLACK), key=lambda side: counts[side])
        self._conflicts = max(0, counts[majority] - (self._size - self._size // 2))
        # C.13: each mild preference of the majority colour can absorb one of these.
        mild = sum(
            p.color_preference.side == majority and p.color_preference.strength < ColorPreferenceStrength.STRONG
            for p in bracket
        )
        # Two absolute preferences (only topscorers may meet then) do not count for C.13.
        absolute = sum(
            p.color_preference.side == majority and p.color_preference.strength == ColorPreferenceStrength.ABSOLUTE
            for p in bracket
        )
        if not any(p.top_scorer for p in bracket):
            absolute = 0
        self._strong_conflicts = max(0, self._conflicts - mild - absolute // 2)
        # Only limits the running time: giving up leads to matching, never to a different pairing.
        self._budget = 20 * self._size + 1000

        # C.9: if the downfloater is the bye assignee, they should have played as many games as possible.
        self._games = None
        if state.is_bye_only_downfloat and not players.lower_list:
            self._games = max((len(p.opponents) for p in unpaired if p in witness.bye_eligible), default=None)

    def _conflict(self, a: Player, b: Player) -> tuple[int, int]:
        """Return the contribution of a pair to C.12 and C.13."""
        side = a.color_preference.side
        if side != b.color_preference.side or side == ColorPreferenceSide.NONE:
            return 0, 0
        weakest = min(a.color_preference.strength, b.color_preference.strength)
        return 1, int(ColorPreferenceStrength.STRONG <= weakest < ColorPreferenceStrength.ABSOLUTE)

    def _is_clean(self, higher: Player, lower: Player) -> bool:
        """Check C.10, C.11, C.15 and C.17 for a pair, and whether it may be paired at all."""
        side = higher.color_preference.side
        if (higher.top_scorer or lower.top_scorer) and side == lower.color_preference.side:
            difference_1, difference_2 = abs(higher.color_difference), abs(lower.color_difference)
            if difference_1 > 1 and difference_2 > 1:  # C.10
                return False
            both_absolute = (
                min(higher.color_preference.strength, lower.color_preference.strength)
                == ColorPreferenceStrength.ABSOLUTE
            )
            if both_absolute and (  # C.11
                (higher.color_double and lower.color_double)
                or (higher.color_double and difference_1 < difference_2)
                or (lower.color_double and difference_2 < difference_1)
            ):
                return False
        if higher.points_with_acceleration > lower.points_with_acceleration:
            if self._state.one_round_played and lower.float_1 == Float.UP:
                return False
            if self._state.two_rounds_played and lower.float_2 == Float.UP:
                return False
        return self._witness.is_allowed(higher, lower)

    def _may_float(self, player: Player) -> bool:
        """Check the criteria of the downfloater which only depend on the player."""
        if self._state.one_round_played and player.float_1 == Float.DOWN:
            return False
        if self._state.two_rounds_played and player.float_2 == Float.DOWN:
            return False
        return self._games is None or len(player.opponents) == self._games

    def _can_float(self, player: Player) -> bool:
        """
        Check C.14, C.16, C.18 and C.20 for the downfloater, then C.8 and the completion of the round.

        False is only returned if the player certainly can not be the downfloater, as the search then moves on to a
        later candidate.
        """
        if not self._may_float(player):
            return False

        rest = [p for p in self._unpaired if p not in self._bracket_set]
        if not self._next_group:
            if not rest and player not in self._witness.bye_eligible:
                return False
            if self._witness.complete([player, *rest]):
                return True
            raise _UndecidedError

        opponents = [p for p in self._next_group if self._witness.is_allowed(player, p)]
        if not opponents:
            return False
        for opponent in opponents[:4]:
            others = [p for p in self._next_group if p != opponent]
            if self._witness.complete([p for p in rest if p != opponent], others):
                return True
        raise _UndecidedError

    @staticmethod
    def _can_reach(players: list[Player], conflicts: int) -> bool:
        """Check that pairing these players can possibly stay within the number of denied colour preferences."""
        unpaired = len(players) - len(players) // 2
        return all(
            sum(p.color_preference.side == side for p in players) - unpaired <= conflicts for side in (WHITE, BLACK)
        )

    def pair(self) -> list[tuple[Player, Player]] | None:
        """Return the pairs of the bracket, the higher ranked player first, or None if it can not be done directly."""
        # The bounds assume that every moved-down player is paired with a resident.
        if len(self._mdps) > len(self._residents):
            return None
        self._bracket_set = set(self._mdps + self._residents)

        pairs: list[tuple[Player, Player]] = []
        conflicts, strong = self._conflicts, self._strong_conflicts
        remainder = list(self._residents)

        # The moved-down players take the best possible residents, one after the other. A resident is only skipped if no
        # pairing with them reaches all bounds, so the first one left is the pairer's choice, if the rest succeeds.
        for index, mdp in enumerate(self._mdps):
            for i, resident in enumerate(remainder):
                c, s = self._conflict(mdp, resident)
                if (
                    c <= conflicts
                    and s <= strong
                    and self._is_clean(mdp, resident)
                    and self._can_reach(self._mdps[index + 1 :] + remainder[:i] + remainder[i + 1 :], conflicts - c)
                ):
                    pairs.append((mdp, remainder.pop(i)))
                    conflicts, strong = conflicts - c, strong - s
                    break
            else:
                return None

        # Giving up here, instead of revising a moved-down player's partner, is necessary: the pairer would prefer an
        # exchange under the earlier partner over no exchange under a later one.
        try:
            homogeneous = self._pair_homogeneous(remainder, conflicts, strong)
        except _UndecidedError:
            return None
        if homogeneous is None:
            return None

        # Without a downfloater, only the completion of the round is left to check.
        if self._size % 2 == 0 and not self._witness.complete(
            [p for p in self._unpaired if p not in self._bracket_set]
        ):
            return None

        return pairs + homogeneous

    def _pair_homogeneous(
        self, players: list[Player], conflicts: int, strong: int
    ) -> list[tuple[Player, Player]] | None:
        """Search S2 for the first transposition that reaches all bounds (depth-first, without recursion)."""
        # Depth-first search in the order of the pairer's preference, so the first success is its choice among all
        # pairings without exchange. Every cut below only removes branches which can not contain a success.
        half = len(players) // 2
        s1, s2 = players[:half], players[half:]
        odd = len(s2) > len(s1)

        # Colour preferences left in S1 and S2, to cut off branches that must exceed one of the conflict budgets.
        left_1, mild_1, left_2, mild_2 = (dict.fromkeys(ColorPreferenceSide, 0) for _ in range(4))
        for group, left, mild in ((s1, left_1, mild_1), (s2, left_2, mild_2)):
            for p in group:
                left[p.color_preference.side] += 1
                mild[p.color_preference.side] += p.color_preference.strength < ColorPreferenceStrength.STRONG
        free = len(s2)
        topscorers = any(p.top_scorer for p in players)

        def count(a: Player, b: Player, change: int) -> None:
            for player, left, mild in ((a, left_1, mild_1), (b, left_2, mild_2)):
                side = player.color_preference.side
                left[side] += change
                mild[side] += change * (player.color_preference.strength < ColorPreferenceStrength.STRONG)

        def is_hopeless(conflicts: int, strong: int) -> bool:
            """Check whether the players left must exceed one of the budgets."""
            # Players of S1 who exceed the players of S2 with a compatible colour must be denied their preference.
            forced_total = strong_total = 0
            for side in (WHITE, BLACK):
                forced = max(0, left_1[side] - (free - left_2[side]))
                forced_total += forced
                # Pairs of two absolute preferences would not count, but these only occur between topscorers.
                if not topscorers:
                    strong_total += max(0, forced - mild_1[side] - mild_2[side])
            return forced_total > conflicts or strong_total > strong

        used = [False] * len(s2)
        first_free = 0
        chosen: list[int] = []
        start = 0

        def is_edge(i: int, j: int, conflicts_left: bool, strong_left: bool) -> bool:
            if i == half:  # the downfloater
                return self._may_float(s2[j])
            c, s = self._conflict(s1[i], s2[j])
            return (c == 0 or conflicts_left) and (s == 0 or strong_left) and self._is_clean(s1[i], s2[j])

        # Each S1 player needs a partner of their own, and a downfloater must be eligible to float.
        lookahead = Lookahead(half + odd, len(s2), is_edge)
        if not all(lookahead.augment(i, used, conflicts > 0, strong > 0) for i in range(half + odd)):
            return None

        while True:
            depth = len(chosen)
            if depth == half:
                if not odd or self._can_float(s2[used.index(False)]):
                    return [(a, s2[j]) for a, j in zip(s1, chosen, strict=True)]
                found = False
            else:
                a = s1[depth]
                found = False
                for j in range(max(start, first_free), len(s2)):
                    if used[j]:
                        continue
                    b = s2[j]
                    c, s = self._conflict(a, b)
                    if c > conflicts or s > strong or not self._is_clean(a, b):
                        continue
                    self._budget -= 1
                    count(a, b, -1)
                    free -= 1
                    if is_hopeless(conflicts - c, strong - s):
                        count(a, b, 1)
                        free += 1
                        continue
                    used[j] = True
                    if not lookahead.choose(depth, j, used, conflicts > c, strong > s, depth + 1):
                        used[j] = False
                        count(a, b, 1)
                        free += 1
                        continue
                    chosen.append(j)
                    conflicts, strong = conflicts - c, strong - s
                    while first_free < len(s2) and used[first_free]:
                        first_free += 1
                    start = 0
                    found = True
                    break

            if found:
                continue

            # Backtrack.
            self._budget -= 1
            if not chosen or self._budget < 0:
                return None
            j = chosen.pop()
            a, b = s1[len(chosen)], s2[j]
            used[j] = False
            first_free = min(first_free, j)
            c, s = self._conflict(a, b)
            conflicts, strong = conflicts + c, strong + s
            count(a, b, 1)
            free += 1
            start = j + 1
