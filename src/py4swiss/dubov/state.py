from dataclasses import dataclass
from typing import Self

from py4swiss.dubov.player import Player


@dataclass(frozen=True, slots=True)
class State:
    """
    Represents the properties of a round pairing, which are the same for all pairing brackets.

    Attributes:
        is_first_round (bool): Whether it is currently the first round
        is_last_round (bool): Whether it is currently the last round
        bracket_bits (int): The number of bits to represent all players
        score_total_bits (int): The number of bits to represent all scores
        score_bit_dict (dict[int, int]): The position of the bits for each score
        upfloat_total_bits (int): The number of bits to represent all numbers of upfloats
        upfloat_bit_dict (dict[int, int]): The number of bits for each number upfloats

    """

    is_first_round: bool
    is_last_round: bool
    bracket_bits: int
    score_total_bits: int
    score_bit_dict: dict[int, int]
    upfloat_total_bits: int
    upfloat_bit_dict: dict[int, int]

    @staticmethod
    def _get_score_bits(players: list[Player]) -> tuple[int, dict[int, int]]:
        """
        Return the number of bits necessary to represent scores as well as a dictionary.

        This refers to all occurrences of all scores between the given players. The returned dictionary contains the
        position of the bits for each score, with higher scores being more significant. Since the score difference
        between a resident and a lower player is smaller for higher scores of the latter, the scores are equivalent to
        the score differences for the purpose of ordering.
        """
        scores = [player.points_with_acceleration for player in players]

        bits = {key: scores.count(key).bit_length() for key in set(scores)}
        cumulative_bits = {}
        running_total = 0

        # Add the sum of all score bits lower than the current one to itself. By doing this, a binary string of length
        # equal to the score bit total can be subdivided into parts at the resulting bit numbers in order to easily
        # separate occurrences of different scores in order of importance from lowest to highest.
        for key in sorted(bits):
            cumulative_bits[key] = running_total
            running_total += bits[key]

        return running_total, cumulative_bits

    @staticmethod
    def _get_upfloat_bits(players: list[Player]) -> tuple[int, dict[int, int]]:
        """
        Return the number of bits necessary to represent numbers of upfloats as well as a dictionary.

        This refers to all occurrences of all numbers of upfloats between the given players. The returned dictionary
        contains the number of bits necessary to represent all occurrences of the given number of upfloats for the given
        players.
        """
        upfloats = [player.upfloats for player in players if player.is_maximum_upfloater]

        bits = {key: upfloats.count(key).bit_length() for key in upfloats}
        cumulative_bits = {}
        running_total = 0

        # Add the sum of all upfloat bits higher than the current one to itself. By doing this, a binary string of
        # length equal to the upfloat bit total can be subdivided into parts at the resulting bit numbers in order to
        # easily separate occurrences of different numbers of upfloats in order of importance from lowest to highest.
        for key in sorted(bits):
            cumulative_bits[key] = running_total
            running_total += bits[key]

        return running_total, cumulative_bits

    @classmethod
    def from_data(cls, players: list[Player], round_number: int, number_of_rounds: int) -> Self:
        """Return a state valid for every bracket of the given players."""
        score_total_bits, score_bit_dict = cls._get_score_bits(players)
        upfloat_total_bits, upfloat_bit_dict = cls._get_upfloat_bits(players)
        return cls(
            is_first_round=round_number == 1,
            is_last_round=round_number == number_of_rounds,
            bracket_bits=len(players).bit_length(),
            score_total_bits=score_total_bits,
            score_bit_dict=score_bit_dict,
            upfloat_total_bits=upfloat_total_bits,
            upfloat_bit_dict=upfloat_bit_dict,
        )
