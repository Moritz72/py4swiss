from collections import Counter
from dataclasses import dataclass
from typing import Self

from py4swiss.dutch.player import Player


@dataclass(slots=True)
class State:
    """
    Represents the properties of a round pairing, which are the same for all pairing brackets.

    The one exception is the flag whether the current score group will downfloat only the bye assignee.

    Attributes:
        one_round_played (bool): Whether at least one round has been played
        two_rounds_played (bool): Whether at least two rounds have been played
        bracket_bits (int): The number of bits to represent all players in the tournament
        total_bits (int): The number of bits to represent all players in the tournament three times over
        score_group_bits (int): The number of bits to represent all players in the largest score group
        score_total_bits (int): The number of bits to represent all score groups
        score_bit_dict (dict[int, int]): The position of the bits for each score
        unplayed_games_rank_dict (dict[int, int]): The rank of each number of played games of potential bye assignees
        bye_score (int | None): The score of the bye assignee

    """

    one_round_played: bool
    two_rounds_played: bool
    bracket_bits: int
    total_bits: int
    score_group_bits: int
    score_total_bits: int
    score_bit_dict: dict[int, int]
    unplayed_games_total_bits: int
    unplayed_games_bit_dict: dict[int, int]
    bye_score: int | None
    is_bye_only_downfloat: bool

    @staticmethod
    def _get_score_bits(players: list[Player]) -> tuple[int, dict[int, int]]:
        """Return the number of bits necessary to represent scores as well as a dictionary."""
        counts = Counter(player.points_with_acceleration for player in players)
        score_bit_dict = {}
        running_total = 0

        for score in sorted(counts):
            score_bit_dict[score] = running_total
            running_total += counts[score].bit_length()

        return running_total, score_bit_dict

    @staticmethod
    def _get_unplayed_games_bits(players: list[Player], bye_score: int | None) -> tuple[int, dict[int, int]]:
        """Return the number of bits necessary to represent unplayed games as well as a dictionary."""
        counts = Counter(len(player.opponents) for player in players if player.points_with_acceleration == bye_score)

        game_bits_dict = {}
        running_total = 0

        # Less played games has a higher position.
        for game_count in sorted(counts, reverse=True):
            game_bits_dict[game_count] = running_total
            running_total += counts[game_count].bit_length()

        return running_total, game_bits_dict

    @classmethod
    def from_data(
        cls,
        players: list[Player],
        round_number: int,
        bye_score: int | None,
        is_bye_only_downfloat: bool,  # noqa: FBT001
    ) -> Self:
        """Return a state given the minimal necessary information."""
        score_total_bits, score_bit_dict = cls._get_score_bits(players)
        unplayed_games_total_bits, unplayed_games_bit_dict = cls._get_unplayed_games_bits(players, bye_score)
        score_group_size = max(Counter(player.points_with_acceleration for player in players).values(), default=0)

        return cls(
            one_round_played=round_number > 1,
            two_rounds_played=round_number > 1 + 1,
            bracket_bits=len(players).bit_length(),
            total_bits=(3 * len(players)).bit_length(),
            score_group_bits=score_group_size.bit_length(),
            score_total_bits=score_total_bits,
            score_bit_dict=score_bit_dict,
            unplayed_games_total_bits=unplayed_games_total_bits,
            unplayed_games_bit_dict=unplayed_games_bit_dict,
            bye_score=bye_score,
            is_bye_only_downfloat=is_bye_only_downfloat,
        )


@dataclass(frozen=True, slots=True)
class BracketPlayers:
    """
    Represents the players of a pairing bracket.

    This includes not only the players (MDPs and residents) within the bracket themselves but also the players of the
    next score group as well as all remaining players.

    Attributes:
        mdp_list (list[Player]): The moved-down players of the bracket
        resident_list (list[Player]): The residents of the bracket
        lower_list (list[Player]): The players of the next score group
        other_list (list[Player]): All players below the next score group

    """

    mdp_list: list[Player]
    resident_list: list[Player]
    lower_list: list[Player]
    other_list: list[Player]
