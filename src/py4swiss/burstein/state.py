from dataclasses import dataclass
from typing import Self

from py4swiss.burstein.player import Player


@dataclass(frozen=True, slots=True)
class State:
    """
    Represents the properties of a round pairing, which are the same for all pairing brackets.

    Attributes:
        bracket_bits (int): The number of bits to represent all players
        score_total_bits (int): The number of bits to represent all scores of players
        score_bit_dict (dict[int, int]): The number of bits for each score of players

    """

    bracket_bits: int
    score_total_bits: int
    score_bit_dict: dict[int, int]

    @staticmethod
    def _get_score_bits(players: list[Player]) -> tuple[int, dict[int, int]]:
        """
        Return the number of bits necessary to represent scores as well as a dictionary.

        This refers to all occurrences of all scores between the given players. The returned dictionary contains the
        number of bits necessary to represent all occurrences of the given score for the given players.
        """
        scores = [player.points_with_acceleration for player in players]

        bits = {key: scores.count(key).bit_length() for key in set(scores)}
        cumulative_bits = {}
        running_total = 0

        # Add the sum of all score  bits higher than the current one to itself. By doing this, a binary string of length
        # equal to the score bit total can be subdivided into parts at the resulting bit numbers in order to easily
        # separate occurrences of different scores in order of importance from lowest to highest.
        for key in sorted(bits):
            cumulative_bits[key] = running_total
            running_total += bits[key]

        return running_total, cumulative_bits

    @classmethod
    def from_data(cls, players: list[Player]) -> Self:
        """Return a state valid for every bracket of the given players."""
        score_total_bits, score_bit_dict = cls._get_score_bits(players)
        return cls(
            bracket_bits=len(players).bit_length(),
            score_total_bits=score_total_bits,
            score_bit_dict=score_bit_dict,
        )
