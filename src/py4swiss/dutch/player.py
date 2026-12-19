from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from functools import total_ordering
from typing import TYPE_CHECKING

import typing_extensions
from trfparse import Color, Result, RoundResult

from py4swiss.common import ColorPreference, Float
from py4swiss.common.player import (
    PLAYED_RESULTS,
    get_color_preference,
    get_pairable_players,
    get_round_points,
    iter_player_points,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

    from trfparse import Player as TrfPlayer

    from py4swiss.common import Tournament


class PlayerRole(int, Enum):
    """The role of a player in a bracket."""

    MDP = 2
    RESIDENT = 1
    LOWER = 0
    OTHER = -1


@total_ordering
@dataclass(slots=True)
class Player:
    """
    A collection of all player related information relevant for pairing.

    Attributes:
        id (int): The starting number of the player acting as a unique identifier
        number (int): The starting number of the player for pairing purposes
        points (int): The current points of the player multiplied by ten
        points_with_acceleration (int): The current points of the player multiplied by ten (including acceleration)
        color_preference (ColorPreference): The color preference of the player
        color_difference (int): The number of played white games of the player minus the number of played black games
        color_double (bool): Whether the previous two played rounds of the player were played with the same color
        float_1 (Float): The float of the player from one round before
        float_2 (Float): The float of the player from two rounds before
        opponents (set[int]): The IDs of the players against which the player already has a played game against
        colors (list[bool): A list of whether the player had the white pieces or not in their played games
        bye_received (bool): Whether the player is not eligible for the pairing-allocated bye anymore
        top_scorer (bool): Whether the player is a topscorer
        role: (PlayerRole): The role of the player in the current bracket (bracket context only)

    """

    id: int
    number: int
    points: int
    points_with_acceleration: int
    color_preference: ColorPreference
    color_difference: int
    color_double: bool
    float_1: Float
    float_2: Float
    opponents: set[int]
    colors: list[bool]
    bye_received: bool
    top_scorer: bool

    role: PlayerRole = PlayerRole.RESIDENT

    def __lt__(self, other: Player) -> bool:
        """Check whether the latter player ranks higher than the former one."""
        # FIDE handbook: "1.2 Order"
        # For pairings purposes only, the players are ranked in order of, respectively
        # 1.2.1 Score
        # 1.2.2 TPN (in ascending order)
        return (self.points_with_acceleration, -self.number) < (other.points_with_acceleration, -other.number)

    def __le__(self, other: Player) -> bool:
        """Check whether the latter player is ranked higher or identical to the former one."""
        return self == other or self < other

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        """Check whether the given players have the same ID."""
        if not isinstance(other, Player):  # pragma: no cover
            return NotImplemented
        return self.id == other.id

    @typing_extensions.override
    def __hash__(self) -> int:
        """Return the hash of the ID."""
        return hash(self.id)


def _get_floats(
    tournament: Tournament, player: TrfPlayer, round_number: int, points_list_dict: dict[int, list[int]]
) -> Float:
    """Return the float of the given player in the round with the given number."""
    if round_number < 0:
        return Float.NONE

    # FIDE handbook: "1.4 Floaters and Floats"
    # 1.4.1 A downfloater is a player who remains unpaired in a bracket and is thus moved to the next bracket. In the
    #       destination bracket, such players are called "moved-down players" (MDPs for short).
    # 1.4.2 After two players with different scores have played each other in a round, the higher ranked player (see
    #       Article 1.2) receives a downfloat, the lower one an upfloat.
    # 1.4.3 A downfloat is also given to any player who receives a pairing-allocated bye (see Article 1.5) or who,
    #       without playing in a round, scores more points than those rewarded for a loss.
    # 1.4.4 No players other than those listed in the previous two articles can receive floats.

    player_point_list = points_list_dict[player.number]
    round_result = player.rounds[round_number]

    if round_result.result not in PLAYED_RESULTS:
        points = get_round_points(tournament, round_result)
        white_loss = RoundResult(opponent=0, color=Color.WHITE, result=Result.LOSS)
        loss_points = get_round_points(tournament, white_loss)
        return Float.DOWN if points > loss_points else Float.NONE

    opponent_point_list = points_list_dict[round_result.opponent]
    player_points = player_point_list[round_number]
    opponent_points = opponent_point_list[round_number]

    if player_points > opponent_points:
        return Float.DOWN
    if player_points < opponent_points:
        return Float.UP
    return Float.NONE


def get_players(trf: Tournament) -> Iterator[Player]:
    """Return a list of all player related information relevant for pairing."""
    round_number = min(len(player.rounds) for player in trf.players)
    is_last_round = round_number == trf.rounds - 1

    # Assume a regular win with white as the best result
    white_win = RoundResult(opponent=0, color=Color.WHITE, result=Result.WIN)
    win_points = get_round_points(trf, white_win)
    max_points = win_points * round_number

    points_list_dict = {player.number: list(iter_player_points(trf, player)) for player in trf.players}
    players = get_pairable_players(trf, round_number)

    accelerations = {}
    for acceleration in trf.accelerations:
        if acceleration.round_number == round_number:
            accelerations[acceleration.number] = round(acceleration.points * 10)

    for i, player in enumerate(players):
        number = i + 1 if trf.use_ranking_id else player.number
        acceleration = accelerations.get(player.number, 0)
        color_preference, color_difference, color_double = get_color_preference(player)
        float_1 = _get_floats(trf, player, round_number - 1, points_list_dict)
        float_2 = _get_floats(trf, player, round_number - 2, points_list_dict)

        played_results = [round_result for round_result in player.rounds if round_result.result in PLAYED_RESULTS]
        opponents = {round_result.opponent for round_result in played_results}
        colors = [round_result.color == Color.WHITE for round_result in played_results]

        # FIDE handbook: "2.1 Absolute Criteria | 2.1.2"
        #  See the Basic Rules for Swiss, Article 4 (A participant who has already received a pairing-allocated bye, or
        #  has already scored in one single round, without playing, as many points as rewarded for a win, shall not
        #  receive the pairing-allocated bye).
        bye_received = any(
            round_result.result == Result.PAIRING_ALLOCATED_BYE
            or (round_result.result not in PLAYED_RESULTS and get_round_points(trf, round_result) >= win_points)
            for round_result in player.rounds
        )

        # FIDE handbook: "1.8 Topscorers"
        # Topscorers are players who have a score of over 50% of the maximum possible score when pairing the final round
        # of the tournament.
        top_scorer = is_last_round and (points_list_dict[player.number][-1] > max_points / 2)

        yield Player(
            id=player.number,
            number=number,
            points=round(player.points * 10),
            points_with_acceleration=round(player.points * 10) + acceleration,
            color_preference=color_preference,
            color_difference=color_difference,
            color_double=color_double,
            float_1=float_1,
            float_2=float_2,
            opponents=opponents,
            colors=colors,
            bye_received=bye_received,
            top_scorer=top_scorer,
        )
