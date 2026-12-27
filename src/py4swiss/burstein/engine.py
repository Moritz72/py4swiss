import typing_extensions

from py4swiss.burstein.bracket import Bracket
from py4swiss.burstein.criteria import absolute, bye, color, quality
from py4swiss.burstein.pairer import Pairer
from py4swiss.burstein.player import Player, get_players
from py4swiss.burstein.state import State
from py4swiss.common import Pairing, PairingEngine, Tournament
from py4swiss.dutch import Engine as DutchEngine
from py4swiss.matching import ByeMatcher, Matcher, PairingChecker


class Engine(PairingEngine):
    """
    A pairing engine implementing the Burstein System according to the FIDE Handbook as of 2025.

    See "C.04.4.2 Burstein System (effective from 1 February 2026)".
    """

    @staticmethod
    def _get_player_pair_score(player_pair: tuple[Player, Player]) -> tuple[int, int, int]:
        """Return a score for a pair of players for purpose of sorting the round pairing."""
        player_1, player_2 = player_pair

        # FIDE handbook: "D. Pairing, colour and publishing rules" | 9.
        # After a pairing is complete, sort the pairs before publishing them.
        # The sorting criteria are (with descending priority)
        #
        # the score of the higher ranked player of the involved pair;
        # the sum of the scores of both players of the involved pair;
        # the rank according to the Initial Order (C.04.2.B) of the higher ranked player of the involved pair.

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
        pairer.determine_pairings()
        return pairer.get_player_pairs()

    @classmethod
    @typing_extensions.override
    def generate_pairings(cls, trf: Tournament) -> list[Pairing]:
        """Return the round pairing of the next round for the given TRF."""
        # FIDE handbook: "1.6 Seeding Rounds"
        # 1.6.1 In order to properly seed the system, some initial rounds, called seeding rounds, are paired following
        #       the rules of the FIDE (Dutch) System.
        # 1.6.2 The number of seeding rounds is equal to half the number of rounds in the tournament (rounded down) or
        #       4 (four), whichever is lower.

        round_number = min(len(player.rounds) for player in trf.players) + 1
        if round_number <= min(trf.rounds // 2, 4):
            return DutchEngine.generate_pairings(trf)

        players = list(get_players(trf))
        players.sort(reverse=True)

        absolute_criteria = (absolute.C1(), absolute.C3())
        bye_criteria = (bye.B3(players), bye.B4(players), bye.B5(players))
        color_critera = (color.E1(trf.initial_color), color.E2(), color.E3(), color.E4(), color.E5())
        pairing_checker = PairingChecker(absolute_criteria, trf.forbidden_groups, round_number)

        player_pairs = []

        if len(players) % 2 == 1:
            # Determine the player to receive the pairing allocated bye.
            bye_matcher = ByeMatcher(players, pairing_checker, absolute.C2(), bye_criteria)
            bye_player = bye_matcher.get_bye()

            player_pairs.append((bye_player, bye_player))
            players.remove(bye_player)

        state = State.from_data(players)
        quality_criteria = (quality.C5(state), quality.C6(state), quality.C7(state), quality.C8(state))
        matcher = Matcher(players, pairing_checker, quality_criteria, color_critera, state.bracket_bits)
        bracket = Bracket(players)

        # Determine the bracket pairings and save the results until there are none left.
        while not bracket.is_finished():
            pairer = Pairer(bracket.players, matcher)
            bracket_pairings = cls._get_bracket_pairs(pairer)

            bracket.apply_pairings(bracket_pairings)
            player_pairs.extend(bracket_pairings)

        # Determine the round pairing from the bracket pairings with the correct order.
        player_pairs.sort(key=cls._get_player_pair_score, reverse=True)
        return [cls._get_pairing(player_pair) for player_pair in player_pairs]
