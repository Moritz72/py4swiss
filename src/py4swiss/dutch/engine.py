import typing_extensions

from py4swiss.common import Pairing, PairingEngine, Tournament
from py4swiss.dutch.bracket import Bracket
from py4swiss.dutch.bye_matcher import ByeMatcher
from py4swiss.dutch.criteria import absolute, bye, color, quality
from py4swiss.dutch.pairer import Pairer
from py4swiss.dutch.player import Player, get_players
from py4swiss.dutch.state import State
from py4swiss.matching import Matcher, PairingChecker


class Engine(PairingEngine):
    """
    A pairing engine implementing the Dutch System according to the FIDE Handbook as of 2026.

    See "C.04.3 FIDE (Dutch) System (effective from 1 February 2026)" for reference.
    """

    @staticmethod
    def _get_player_pair_score(player_pair: tuple[Player, Player]) -> tuple[int, int, int]:
        """Return a score for a pair of players for purpose of sorting the round pairing."""
        player_1, player_2 = player_pair

        # FIDE handbook: "C.04.2 | 3 Pairing, Colour and Publishing Rules | 3.6"
        # After a pairing is complete, sort the pairs before publishing them. The recommended sorting criteria are (with
        # descending priority):
        # 3.6.1 the highest score of the higher ranked participant of the involved pairs;
        # 3.6.2 the highest sum of the scores of both participants of the involved pairs;
        # 3.6.3 the smallest TPN of the higher ranked participant of the involved pairs.

        # Note that for some reason, here, "score" and "ranked" uses the points without acceleration while in all other
        # cases, like the color criterion E.5, the points with acceleration are used. Or at least that is how
        # bbpPairings sees it.

        if player_1 == player_2:
            return -1, -1, -1
        if (player_2.points, -player_2.number) > (player_1.points, -player_1.number):
            player_1, player_2 = player_2, player_1

        return player_1.points, player_2.points, -player_1.number

    @staticmethod
    def _get_pairing(player_pair: tuple[Player, Player]) -> Pairing:
        """Return a pairing from a pair of players."""
        player_1, player_2 = player_pair

        # Players are denoted by their starting number, whilst the pairing-allocated bye is denoted by 0.
        if player_1 == player_2:
            return Pairing(white=player_1.id, black=0)
        return Pairing(white=player_1.id, black=player_2.id)

    @staticmethod
    def _get_bracket_pairs(pairer: Pairer) -> list[tuple[Player, Player]]:
        """Return the chosen players to be paired in the bracket."""
        pairer.determine_heterogeneous_s1()
        pairer.determine_heterogeneous_s2()

        pairer.determine_homogeneous_exchanges()
        pairer.determine_moves_from_s1_to_s2()
        pairer.determine_moves_from_s2_to_s1()
        pairer.perform_homogeneous_exchanges()
        pairer.transpose_homogeneous_s2()

        return pairer.get_player_pairs()

    @classmethod
    @typing_extensions.override
    def generate_pairings(cls, trf: Tournament) -> list[Pairing]:
        """Return the round pairing of the next round for the given TRF."""
        round_number = min(len(player.rounds) for player in trf.players) + 1

        players = list(get_players(trf))
        players.sort(reverse=True)

        absolute_criteria = (absolute.C1(), absolute.C3())
        bye_criteria = (bye.B5(players), bye.B6(players))
        color_critera = (color.E1(), color.E2(), color.E3(), color.E4(), color.E5(trf.initial_color))
        pairing_checker = PairingChecker(absolute_criteria, trf.forbidden_groups, round_number)

        player_pairs = []

        if len(players) % 2 == 1:
            # Determine the score of the bye assignee.
            bye_matcher = ByeMatcher(players, pairing_checker, absolute.C2(), bye_criteria)
            bye_matcher.get_bye()
            bye_score = bye_matcher.get_bye_score()
            is_bye_only_downfloat = bye_matcher.is_bye_only_downfloat()
        else:
            bye_score = None
            is_bye_only_downfloat = False

        state = State.from_data(players, round_number, bye_score, is_bye_only_downfloat)
        quality_criteria = (
            quality.C5(state),
            quality.C6(state),
            quality.C7(state),
            quality.C8(state),
            quality.C9(state),
            quality.C10(state),
            quality.C11(state),
            quality.C12(state),
            quality.C13(state),
            quality.C14(state),
            quality.C15(state),
            quality.C16(state),
            quality.C17(state),
            quality.C18(state),
            quality.C19(state),
            quality.C20(state),
            quality.C21(state),
        )
        matcher = Matcher(players, pairing_checker, quality_criteria, color_critera, 3 * state.bracket_bits)
        bracket = Bracket(players)

        # Determine bracket pairings and save the results until there are none left.
        while not bracket.is_finished():
            pairer = Pairer(matcher, state, bracket.get_current_bracket())
            bracket_pairings = cls._get_bracket_pairs(pairer)
            pairer.update_is_bye_only_downfloat()

            bracket.apply_pairings(bracket_pairings)
            player_pairs.extend(bracket_pairings)

        bye_assignee = bracket.get_bye_assignee()
        if bye_assignee is not None:
            player_pairs.append((bye_assignee, bye_assignee))

        # Determine the round pairing from the bracket pairings with the correct order.
        player_pairs.sort(key=cls._get_player_pair_score, reverse=True)
        return [cls._get_pairing(player_pair) for player_pair in player_pairs]
