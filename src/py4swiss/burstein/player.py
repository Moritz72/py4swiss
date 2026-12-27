from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from functools import total_ordering
from typing import TYPE_CHECKING

import typing_extensions
from trfparse import Color, Result, RoundResult

from py4swiss.common.player import PLAYED_RESULTS, get_color_preference, get_pairable_players, get_round_points

if TYPE_CHECKING:
    from collections.abc import Iterator

    from py4swiss.common import ColorPreference, Tournament


class PlayerRole(int, Enum):
    """The role of a player in a bracket."""

    RESIDENT = 2
    LOWER = 1
    NONE = 0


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
        buchholz (int): Sum of the scores of the opponents the player met
        sonneborn_berger (int): Sum of the scores of the opponents the player met times the points scored against them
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
    buchholz: int
    sonneborn_berger: int
    opponents: set[int]
    colors: list[bool]
    bye_received: bool

    role: PlayerRole = PlayerRole.RESIDENT

    def __lt__(self, other: Player) -> bool:
        """Check whether the latter player ranks higher than the former one."""
        # FIDE handbook: "1.8 Ranking Order"
        # After the seeding rounds (see Article 1.6), for pairings purposes only, the players in a bracket are ranked in
        # order of, respectively:
        # 1.8.1 (Opposition Evaluation) Index, which is a sequence of the methods seen in Article 1.7.1, to be applied
        #       in the following order (any subsequent method is used when preceding method(s) yield equal values):
        #           1. Buchholz (see Article 1.7.1.1)
        #           2. Sonneborn-Berger (see Article 1.7.1.2)
        # 1.8.2 TPN, in ascending order (see Article 1.1)
        own_score = (self.buchholz, self.sonneborn_berger, -self.number)
        other_score = (other.buchholz, other.sonneborn_berger, -other.number)

        return own_score < other_score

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


def _get_buchholz_dict(trf: Tournament) -> dict[int, int]:
    """Return a map from starting number to the Buchholz of all players."""
    points_dict = {player.number: round(player.points * 10) for player in trf.players}
    buchholz_dict = {}

    # FIDE handbook: "1.7 Opposition Evaluation | 1.7.2 Common Rules | 3."
    # Exception: if a player has a series of consecutive zero-point-byes up to the current round, each of the ones
    # gathered in previous rounds, for the benefit of the player's actual over-the-board opponents, is considered as a
    # draw.

    white_draw = RoundResult(opponent=0, color=Color.WHITE, result=Result.DRAW)
    draw_points = get_round_points(trf, white_draw)
    for player in trf.players:
        if all(round_result.result == Result.ZERO_POINT_BYE for round_result in player.rounds):
            points_dict[player.number] = draw_points * len(player.rounds)

    # FIDE handbook: "1.7 Opposition Evaluation | 1.7.1 Sorting Methods | 1. Buchholz"
    # It is the sum of the (current) scores of the opponents the player met.

    for player in trf.players:
        scores = [
            points_dict[round_result.opponent] if round_result.result in PLAYED_RESULTS else points_dict[player.number]
            for round_result in player.rounds
        ]
        buchholz_dict[player.number] = sum(scores)

    return buchholz_dict


def _get_sonneborn_berger_dict(trf: Tournament) -> dict[int, int]:
    """Return a map from starting number to the Sonneborn Berger of all players."""
    points_dict = {player.number: round(player.points * 10) for player in trf.players}
    sonneborn_berger_dict = {}

    # FIDE handbook: "1.7 Opposition Evaluation | 1.7.1  Sorting Methods | 1. Sonneborn-Berger"
    # It is the sum of the products given by the points the player earned against each opponent times the (current)
    # scores of that opponent.

    for player in trf.players:
        scores = [
            points_dict[round_result.opponent] if round_result.result in PLAYED_RESULTS else points_dict[player.number]
            for round_result in player.rounds
        ]
        multiplied_scores = [
            score * get_round_points(trf, round_result)
            for score, round_result in zip(scores, player.rounds, strict=True)
        ]
        sonneborn_berger_dict[player.number] = sum(multiplied_scores)

    return sonneborn_berger_dict


def get_players(trf: Tournament) -> Iterator[Player]:
    """Return a list of all player related information relevant for pairing."""
    buchholz_dict = _get_buchholz_dict(trf)
    sonneborn_berger_dict = _get_sonneborn_berger_dict(trf)

    round_number = min(len(player.rounds) for player in trf.players)
    players = get_pairable_players(trf, round_number + 1)

    accelerations = {}
    for acceleration in trf.accelerations:
        if acceleration.round_number == round_number + 1:
            accelerations[acceleration.number] = round(acceleration.points * 10)

    for i, player in enumerate(players):
        number = i + 1 if trf.use_ranking_id else player.number
        acceleration = accelerations.get(player.number, 0)
        color_preference, _, _ = get_color_preference(player)

        played_results = [round_result for round_result in player.rounds if round_result.result in PLAYED_RESULTS]
        opponents = {round_result.opponent for round_result in played_results}
        colors = [round_result.color == Color.WHITE for round_result in played_results]
        results = {round_result.result for round_result in player.rounds}

        pairing_allocated_bye = Result.PAIRING_ALLOCATED_BYE in results
        forfeit_win = Result.FORFEIT_WIN in results
        bye_received = pairing_allocated_bye or forfeit_win

        yield Player(
            id=player.number,
            number=number,
            points=round(player.points * 10),
            points_with_acceleration=round(player.points * 10) + acceleration,
            color_preference=color_preference,
            buchholz=buchholz_dict[player.number],
            sonneborn_berger=sonneborn_berger_dict[player.number],
            opponents=opponents,
            colors=colors,
            bye_received=bye_received,
        )
