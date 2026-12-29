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
from py4swiss.common.color_preference import ColorPreferenceStrength
from py4swiss.dutch.player import Player
from py4swiss.dutch.state import BracketPlayers, State
from py4swiss.dutch_fast.completion import CompletionWitness
from py4swiss.dutch_fast.conflicts import Conflicts
from py4swiss.dutch_fast.search import BLACK, WHITE, TranspositionSearch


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
        self._bracket_set = set(players.mdp_list + players.resident_list)

        bracket = self._mdps + self._residents
        self._size = len(bracket)

        # C.12: at most one player of each pair can be denied their preference, so only the surplus is unavoidable.
        counts = {side: sum(p.color_preference.side == side for p in bracket) for side in (WHITE, BLACK)}
        # Both counts are lower bounds over all pairings of the bracket. A pairing reaching them can not be improved on.
        majority = max((WHITE, BLACK), key=lambda side: counts[side])
        conflicts = max(0, counts[majority] - (self._size - self._size // 2))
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
        self._bounds = Conflicts(conflicts, max(0, conflicts - mild - absolute // 2))
        # C.9: if the downfloater is the bye assignee, they should have played as many games as possible.
        self._games = None
        if state.is_bye_only_downfloat and not players.lower_list:
            self._games = max((len(p.opponents) for p in unpaired if p in witness.bye_eligible), default=None)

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

    def _pair_moved_down_players(self) -> tuple[list[tuple[Player, Player]], list[Player], Conflicts] | None:
        """
        Give the moved-down players the best possible residents, one after the other.

        A resident is only skipped if no pairing with them reaches all bounds, so the first one left is the pairer's
        choice, if the rest succeeds. Return the pairs, the remaining residents and the remaining conflict budget.
        """
        pairs: list[tuple[Player, Player]] = []
        budget = self._bounds
        remainder = list(self._residents)

        for index, mdp in enumerate(self._mdps):
            for i, resident in enumerate(remainder):
                conflicts = Conflicts.of_pair(mdp, resident)
                others = self._mdps[index + 1 :] + remainder[:i] + remainder[i + 1 :]
                if (
                    conflicts.fits(budget)
                    and self._is_clean(mdp, resident)
                    and self._can_reach(others, budget.total - conflicts.total)
                ):
                    pairs.append((mdp, remainder.pop(i)))
                    budget = budget.minus(conflicts)
                    break
            else:
                return None

        return pairs, remainder, budget

    def pair(self) -> list[tuple[Player, Player]] | None:
        """Return the pairs of the bracket, the higher ranked player first, or None if it can not be done directly."""
        # The bounds assume that every moved-down player is paired with a resident.
        if len(self._mdps) > len(self._residents):
            return None

        moved_down = self._pair_moved_down_players()
        if moved_down is None:
            return None
        pairs, remainder, budget = moved_down

        # Giving up here, instead of revising a moved-down player's partner, is necessary: the pairer would prefer an
        # exchange under the earlier partner over no exchange under a later one.
        search = TranspositionSearch(
            remainder,
            budget,
            is_clean=self._is_clean,
            may_float=self._may_float,
            can_float=self._can_float,
            max_steps=20 * self._size + 1000,
        )
        try:
            homogeneous = search.run()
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
