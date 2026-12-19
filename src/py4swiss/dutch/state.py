from dataclasses import dataclass

from py4swiss.dutch.player import Player


@dataclass(frozen=True, slots=True)
class State:
    """
    Represents the state of a pairing bracket.

    This includes not only the players (MDPs and residents) within the bracket themselves but also the players of the
    next score group, all remaining players as well as various properties of the bracket.

    Attributes:
        mdp_list (list[Player]): The moved-down players of the bracket
        resident_list (list[Player]): The residents of the bracket
        lower_list (list[Player]): The players of the next score group
        other_list (list[Player]): All players below the next score group
        one_round_played (bool): Whether at least one round has been played
        two_rounds_played (bool): Whether at least two rounds have been played
        last_pairing_bracket (bool): Whether this is the last pairing bracket
        bracket_bits (int): The number of bits to represent all players in this and the next bracket
        total_bits (int): The number of bits to represent all players in the tournament
        score_group_bits (int): The number of bits to represent all players in the largest score group
        score_total_bits (int): The number of bits to represent all score groups
        score_bit_dict (dict[int, int]): The position of the bits for each score
        bye_score (int | None): The score of the bye assignee
        single_downfloater_bye_assignee (bool): Whether the only downfloater is going to receive the bye
        unplayed_games_rank_dict (dict[int, int]): The rank of each number of played games of potential bye assignees

    """

    mdp_list: list[Player]
    resident_list: list[Player]
    lower_list: list[Player]
    other_list: list[Player]
    one_round_played: bool
    two_rounds_played: bool
    last_pairing_bracket: bool
    bracket_bits: int
    total_bits: int
    score_group_bits: int
    score_total_bits: int
    score_bit_dict: dict[int, int]
    bye_score: int | None
    single_downfloater_bye_assignee: bool
    unplayed_games_rank_dict: dict[int, int]
