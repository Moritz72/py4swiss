"""
A Dutch engine for large tournaments. It returns the same pairings as py4swiss.dutch, but does less work.

Each bracket is paired by the first of these which is able to guarantee the correct result:

1. Direct construction, see DirectBracket. No matching is involved.
2. Matching of the bracket and the next score group only. Every pairing of the whole field restricts to a candidate of
   this smaller problem with the same quality, so if the best candidate still allows to complete the round, it is also
   the best one for the whole field.
3. Matching of all unpaired players, as in py4swiss.dutch.
"""

from collections import Counter
from typing import ClassVar

import typing_extensions

from py4swiss.common import Pairing, Tournament
from py4swiss.dutch.bracket import Bracket
from py4swiss.dutch.bye_matcher import ByeMatcher
from py4swiss.dutch.criteria import absolute, bye, color, quality
from py4swiss.dutch.engine import Engine as DutchEngine
from py4swiss.dutch.pairer import Pairer
from py4swiss.dutch.player import Player, get_players
from py4swiss.dutch.state import BracketPlayers, State
from py4swiss.dutch_fast.completion import CompletionWitness
from py4swiss.dutch_fast.direct import DirectBracket
from py4swiss.dutch_fast.matcher import OpenMatcher, OpenPairer
from py4swiss.matching import ColorCriterion, Matcher, PairingChecker, QualityCriterion


class Engine(DutchEngine):
    """Pairing engine for the Dutch system, optimized for large tournaments."""

    # Switches for testing. They only affect the running time, never the pairings.
    use_direct: ClassVar[bool] = True
    max_reduced_share: ClassVar[float] = 0.9

    # How often each way of pairing a bracket was used in the last round pairing.
    statistics: ClassVar[Counter[str]] = Counter()

    @staticmethod
    def _next_group_may_get_bye(state: State, current: BracketPlayers) -> bool:
        """Check whether there is a next score group and it is low enough to contain the bye assignee."""
        if not current.lower_list or state.bye_score is None:
            return False
        return current.lower_list[0].points_with_acceleration <= state.bye_score

    @classmethod
    def _get_bye_state(
        cls, players: list[Player], checker: PairingChecker[Player], eligible: list[Player]
    ) -> tuple[int, bool]:
        """Determine the score of the bye assignee and whether the top score group only downfloats the bye."""
        # Weighted matching of the whole field is only needed, if the simple argument fails: no bye score can be lower
        # than that of the lowest eligible player.
        if eligible:
            lowest = min(player.points_with_acceleration for player in eligible)
            top = players[0].points_with_acceleration
            candidates = [player for player in reversed(eligible) if player.points_with_acceleration == lowest]

            # With everyone on the same score, the next bracket can not receive any downfloater.
            everyone_top = players[-1].points_with_acceleration == top
            if lowest < top or everyone_top:
                # A completion with a bye assignee of the lowest possible score proves that this is the bye score.
                for candidate in candidates[:4]:
                    witness = CompletionWitness(checker, set())
                    if witness.complete([player for player in players if player != candidate]):
                        return lowest, everyone_top

        bye_criteria = (bye.B5(players), bye.B6(players))
        bye_matcher = ByeMatcher(players, checker, absolute.C2(), bye_criteria)
        bye_matcher.get_bye()
        return bye_matcher.get_bye_score(), bye_matcher.is_bye_only_downfloat()

    @classmethod
    def _pair_directly(
        cls, state: State, current: BracketPlayers, unpaired: list[Player], witness: CompletionWitness
    ) -> list[tuple[Player, Player]] | None:
        """Try to construct the bracket pairing."""
        # If the next score group may receive the bye, the flag for C.9 can only be derived without matching if there
        # is nobody below that group.
        if current.other_list and cls._next_group_may_get_bye(state, current):
            return None
        # For the last group, DirectBracket handles C.9 itself.
        if state.is_bye_only_downfloat and current.lower_list:
            # C.9 is the same for all candidates, if all possible bye assignees have played equally many games.
            games = {len(p.opponents) for p in unpaired if p.points_with_acceleration == state.bye_score}
            if len(games) > 1:
                return None
        return DirectBracket(state, current, unpaired, witness).pair()

    @classmethod
    def _update_is_bye_only_downfloat(cls, state: State, current: BracketPlayers) -> None:
        """Do what Pairer.update_is_bye_only_downfloat does after a directly constructed bracket."""
        if state.is_bye_only_downfloat:
            state.is_bye_only_downfloat = False
        else:
            # If the next score group may receive the bye, nobody is below it, so nobody can have been paired there.
            state.is_bye_only_downfloat = cls._next_group_may_get_bye(state, current)

    @classmethod
    def _pair_reduced(
        cls,
        state: State,
        current: BracketPlayers,
        unpaired: list[Player],
        witness: CompletionWitness,
        checker: PairingChecker[Player],
        quality_criteria: tuple[QualityCriterion[Player], ...],
        color_criteria: tuple[ColorCriterion[Player], ...],
    ) -> tuple[list[tuple[Player, Player]], Pairer] | None:
        """Try to pair the bracket with a matching which leaves out the players below the next score group."""
        # The conditions make sure that C.9 and the bye do not depend on anyone left out.
        if not current.other_list or state.is_bye_only_downfloat or cls._next_group_may_get_bye(state, current):
            return None

        players = current.mdp_list + current.resident_list + current.lower_list
        if len(players) > cls.max_reduced_share * len(unpaired):
            return None

        # C.5 is left out, as it is taken care of by the completion check.
        matcher = OpenMatcher(players, checker, quality_criteria[1:], color_criteria, 3 * state.bracket_bits)
        reduced = BracketPlayers(current.mdp_list, current.resident_list, current.lower_list, [])
        pairer = OpenPairer(matcher, state, reduced)
        pairs = cls._get_bracket_pairs(pairer)

        # The whole candidate has to be completable, including the pairs which C.8 counted in its favour.
        matcher.update_matching()
        paired = {player for player, match in matcher.matching.items() if player != match}
        if not witness.complete([player for player in unpaired if player not in paired]):
            return None
        return pairs, pairer

    @classmethod
    @typing_extensions.override
    def generate_pairings(cls, trf: Tournament) -> list[Pairing]:
        round_number = min(len(player.rounds) for player in trf.players) + 1

        players = list(get_players(trf))
        players.sort(reverse=True)

        color_criteria = (color.E1(), color.E2(), color.E3(), color.E4(), color.E5(trf.initial_color))
        checker = PairingChecker((absolute.C1(), absolute.C3()), trf.forbidden_groups, round_number)
        eligible = [player for player in players if absolute.C2().evaluate(player, player)]

        bye_score, is_bye_only_downfloat = None, False
        if len(players) % 2 == 1:
            bye_score, is_bye_only_downfloat = cls._get_bye_state(players, checker, eligible)

        state = State.from_data(players, round_number, bye_score, is_bye_only_downfloat)
        quality_criteria = tuple(getattr(quality, f"C{i}")(state) for i in range(5, 22))
        witness = CompletionWitness(
            checker, {p for p in eligible if bye_score is not None and p.points_with_acceleration <= bye_score}
        )

        # Only used to assign colours. Without players it is cheap to set up.
        coloring = Matcher([], checker, quality_criteria, color_criteria, 0)

        player_pairs: list[tuple[Player, Player]] = []
        unpaired = dict.fromkeys(players)  # keeps the order by rank
        bracket = Bracket(players)
        cls.statistics = Counter()

        while not bracket.is_finished():
            current = bracket.get_current_bracket()
            pairer: Pairer | None = None
            pairs = cls._pair_directly(state, current, list(unpaired), witness) if cls.use_direct else None

            if pairs is not None:
                cls.statistics["direct"] += 1
                pairs = [coloring.get_player_pair(higher, lower) for higher, lower in pairs]
                cls._update_is_bye_only_downfloat(state, current)
            else:
                reduced = cls._pair_reduced(
                    state, current, list(unpaired), witness, checker, quality_criteria, color_criteria
                )
                if reduced is not None:
                    cls.statistics["reduced"] += 1
                    pairs, pairer = reduced
                else:
                    cls.statistics["full"] += 1
                    remaining = current.mdp_list + current.resident_list + current.lower_list + current.other_list
                    matcher = Matcher(remaining, checker, quality_criteria, color_criteria, 3 * state.bracket_bits)
                    pairer = Pairer(matcher, state, current)
                    pairs = cls._get_bracket_pairs(pairer)
                pairer.update_is_bye_only_downfloat()

            bracket.apply_pairings(pairs)
            player_pairs.extend(pairs)
            for pair in pairs:
                for player in pair:
                    unpaired.pop(player, None)

        bye_assignee = bracket.get_bye_assignee()
        if bye_assignee is not None:
            player_pairs.append((bye_assignee, bye_assignee))

        player_pairs.sort(key=cls._get_player_pair_score, reverse=True)
        return [cls._get_pairing(player_pair) for player_pair in player_pairs]
