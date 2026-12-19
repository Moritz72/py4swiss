from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from functools import total_ordering
from typing import TYPE_CHECKING

import typing_extensions
from trfparse import Color, Result

from py4swiss.common import ColorPreference, ColorPreferenceSide, ColorPreferenceStrength
from py4swiss.common.player import PLAYED_RESULTS, get_color_preference, get_pairable_players, iter_player_points

if TYPE_CHECKING:
    from collections.abc import Iterator

    from trfparse import Player as TrfPlayer

    from py4swiss.common import Tournament


class PlayerRole(int, Enum):
    """The role of a player in a bracket."""

    RESIDENT = 1
    LOWER = 0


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
        upfloat (int): The number of times the player has been upfloated
        previous_upfloat (bool): Whether the player was upfloated in the previous round
        is_maximum_upfloater (bool): Whether the player is a maximum upfloater
        aro (int): The average rating of the opponents of the player
        opponents (set[int]): The IDs of the players against which the player already has a played game against
        colors (list[bool): A list of whether the player had the white pieces or not in their played games
        bye_received (bool): Whether the player already had a bye or forfeit win
        role: (PlayerRole): The role of the player in the current bracket (bracket context only)

    """

    id: int
    number: int
    points: int
    points_with_acceleration: int
    color_preference: ColorPreference
    upfloats: int
    previous_upfloat: bool
    is_maximum_upfloater: bool
    aro: int
    opponents: set[int]
    colors: list[bool]
    bye_received: bool

    role: PlayerRole = PlayerRole.RESIDENT

    def __lt__(self, other: Player) -> bool:
        """Check whether the latter player ranks higher than the former one."""
        # FIDE handbook: "A.2 Order"
        # For pairings purposes only, the players are ranked in order of, respectively
        # a. score
        # b. pairing numbers assigned to the players accordingly to the initial ranking list and subsequent
        #    modifications depending on possible late entries or rating adjustments
        return (self.points_with_acceleration, -self.number) < (other.points_with_acceleration, -other.number)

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


def _get_floats(player: TrfPlayer, points_list_dict: dict[int, list[int]]) -> tuple[int, bool]:
    """Return the number of upfloats of the given player as well as whether they upfloated in the previous round."""
    upfloats = 0
    current_upfloat = False
    player_point_list = points_list_dict[player.number]

    for i, round_result in enumerate(player.rounds):
        if round_result.result not in PLAYED_RESULTS:
            current_upfloat = False
            continue

        opponent_point_list = points_list_dict[round_result.opponent]
        player_points = player_point_list[i]
        opponent_points = opponent_point_list[i]

        current_upfloat = opponent_points > player_points
        upfloats += int(current_upfloat)

    return upfloats, current_upfloat


def _get_aro(trf: Tournament) -> dict[int, int]:
    """Return a map from starting number to the average rating of opponents (ARO) of all players."""
    rating_dict = {player.number: player.rating or 0 for player in trf.players}
    aro_dict = {}

    # FIDE handbook: "1.7 Average Rating of Opponents (ARO)"
    # 1.7.1 ARO is defined for each player who has played at least one game. It is given by the sum of the ratings of
    #       the opponents the player met over-the-board (i.e. only played games are used to compute ARO), divided by the
    #       number of such opponents, and rounded to the nearest integer number (the higher, if the division ends for
    #       0.5).
    # 1.7.2 ARO is computed for each player after each round as a basis for the pairings of the next round.
    # 1.7.3 If a player has yet to play a game, their ARO is zero.
    for player in trf.players:
        ratings = [
            rating_dict[round_result.opponent]
            for round_result in player.rounds
            if round_result.result in PLAYED_RESULTS
        ]
        aro_dict[player.number] = int(sum(ratings) / max(len(ratings), 1) + 0.5)

    return aro_dict


def get_players(trf: Tournament) -> Iterator[Player]:
    """Return a list of all player related information relevant for pairing."""
    points_list_dict = {player.number: list(iter_player_points(trf, player)) for player in trf.players}
    aro_dict = _get_aro(trf)

    # FIDE handbook: "1.8 Maximum Upfloater"
    # 1.8.1 A player is said to be a maximum upfloater when they have already been upfloated a maximum number of
    #       times (MaxT).
    # 1.8.2 MaxT is a parameter whose value depends on the number of rounds in the tournament (Rnds), and is
    #       computed with the following formula:
    #           MaxT = 2 + [Rnds/5]  noqa: ERA001
    #       where [Rnds/5] means Rnds divided by 5 and rounded downwards.
    max_t = 2 + trf.rounds // 5

    round_number = min(len(player.rounds) for player in trf.players)
    players = get_pairable_players(trf, round_number)

    accelerations = {}
    for acceleration in trf.accelerations:
        if acceleration.round_number == round_number:
            accelerations[acceleration.number] = round(acceleration.points * 10)

    for i, player in enumerate(players):
        number = i + 1 if trf.use_ranking_id else player.number
        acceleration = accelerations.get(player.number, 0)
        upfloats, previous_upfloat = _get_floats(player, points_list_dict)
        is_maximum_upfloater = upfloats >= max_t

        played_results = [round_result for round_result in player.rounds if round_result.result in PLAYED_RESULTS]
        opponents = {round_result.opponent for round_result in played_results}
        colors = [round_result.color == Color.WHITE for round_result in played_results]
        results = {round_result.result for round_result in player.rounds}

        # 1.6.4 Players who did not play any games are considered to have a mild colour preference for Black.
        if len(played_results) > 0:
            color_preference, _, _ = get_color_preference(player)
        else:
            color_preference = ColorPreference(side=ColorPreferenceSide.BLACK, strength=ColorPreferenceStrength.MILD)

        pairing_allocated_bye = Result.PAIRING_ALLOCATED_BYE in results
        forfeit_win = Result.FORFEIT_WIN in results
        bye_received = pairing_allocated_bye or forfeit_win

        yield Player(
            id=player.number,
            number=number,
            points=round(player.points * 10),
            points_with_acceleration=round(player.points * 10) + acceleration,
            color_preference=color_preference,
            upfloats=upfloats,
            previous_upfloat=previous_upfloat,
            is_maximum_upfloater=is_maximum_upfloater,
            aro=aro_dict[player.number],
            opponents=opponents,
            colors=colors,
            bye_received=bye_received,
        )
