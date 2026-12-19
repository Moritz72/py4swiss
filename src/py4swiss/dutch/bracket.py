from collections import Counter
from itertools import groupby

from py4swiss.dutch.player import Player, PlayerRole
from py4swiss.dutch.state import State


class Bracket:
    """
    A class for keeping and updating score groups as well as determining the current bracket.

    FIDE handbook: "1.3 Scoregroups and Pairing Brackets"
    1.3.1 A scoregroup is composed of all the players with the same score.
    1.3.2 A (pairing) bracket is a group of players to be paired. It is composed of players coming from a non-empty
          scoregroup (called resident players) and (possibly) of players who remained unpaired after the pairing of the
          previous bracket.
    1.3.3 A (pairing) bracket is homogeneous if all the players have the same score; otherwise, it is heterogeneous.
    1.3.4 A remainder pairing bracket ("remainder") is a sub-bracket of a heterogeneous bracket, containing some of its
          resident players (see Article 3.3 for further details).
    """

    def __init__(
        self,
        players: list[Player],
        round_number: int,
        bye_score: int | None,
        single_downfloater_bye_assignee: bool,  # noqa: FBT001
    ) -> None:
        """Initialize new brackets."""
        self._brackets: list[list[Player]] = [
            list(group) for score, group in groupby(players, key=lambda p: p.points_with_acceleration)
        ]
        self._round_number: int = round_number
        self._bye_score: int | None = bye_score
        self._single_downfloater_bye_assignee: bool = single_downfloater_bye_assignee

        self._index: int = 0
        self._mdp_list: list[Player] = []

        self._total_bits: int = (3 * len(players)).bit_length()
        self._score_group_bits: int = max((len(group) for group in self._brackets), default=0).bit_length()
        self._score_total_bits, self._score_bit_dict = self._get_score_bits(players)
        self._unplayed_games_rank_dict: dict[int, int] = self._get_unplayed_games_ranks(players, bye_score)

        self._assign_roles()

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
    def _get_unplayed_games_ranks(players: list[Player], bye_score: int | None) -> dict[int, int]:
        """Return a rank for each number of played games of players with the score of the bye assignee."""
        games = [len(player.opponents) for player in players if player.points_with_acceleration == bye_score]

        # The more games a player has played, the lower their rank. Thus, maximizing the sum of ranks of all paired
        # players leaves the player with the fewest unplayed games for the pairing-allocated bye.
        return {count: rank for rank, count in enumerate(sorted(games, reverse=True))}

    def _get_resident_list(self) -> list[Player]:
        """Return the residents of the current bracket."""
        if self._index >= len(self._brackets):
            return []
        return self._brackets[self._index]

    def _get_lower_list(self) -> list[Player]:
        """Return the residents of the next bracket."""
        if self._index + 1 >= len(self._brackets):
            return []
        return self._brackets[self._index + 1]

    def _get_other_list(self) -> list[Player]:
        """Return the players below the next bracket."""
        return [player for bracket in self._brackets[self._index + 2 :] for player in bracket]

    def _assign_roles(self) -> None:
        """Assign roles to the relevant player for the current bracket."""
        for mdp in self._mdp_list:
            mdp.role = PlayerRole.MDP

        for resident in self._get_resident_list():
            resident.role = PlayerRole.RESIDENT

        for lower in self._get_lower_list():
            lower.role = PlayerRole.LOWER

        for other in self._get_other_list():
            other.role = PlayerRole.OTHER

    def _updated_single_downfloater_bye_assignee(self, provisional_matching: dict[Player, Player]) -> bool:
        """Return the value of the singe downfloater bye assignee."""
        if self._bye_score is None:
            return False

        # Check whether the only downfloater of the new current bracket is going to be the player receiving the
        # pairing-allocated bye, i.e. whether none of its players are provisionally paired with a lower ranked score
        # group.
        resident_list = self._get_resident_list()
        if len(resident_list) == 0:
            return False

        resident_points = resident_list[0].points_with_acceleration
        if resident_points < self._bye_score:
            return False

        return all(
            provisional_matching[player].points_with_acceleration >= resident_points
            for player in self._mdp_list + resident_list
        )

    def is_finished(self) -> bool:
        """Check whether all brackets have been exhausted."""
        return self._index == len(self._brackets)

    def get_current_bracket(self) -> State:
        """Return the current bracket."""
        resident_list = self._get_resident_list()
        lower_list = self._get_lower_list()

        return State(
            mdp_list=self._mdp_list,
            resident_list=resident_list,
            lower_list=lower_list,
            other_list=self._get_other_list(),
            one_round_played=self._round_number > 1,
            two_rounds_played=self._round_number > 1 + 1,
            last_pairing_bracket=not bool(lower_list),
            bracket_bits=len(self._mdp_list + resident_list + lower_list).bit_length(),
            total_bits=self._total_bits,
            score_group_bits=self._score_group_bits,
            score_total_bits=self._score_total_bits,
            score_bit_dict=self._score_bit_dict,
            bye_score=self._bye_score,
            single_downfloater_bye_assignee=self._single_downfloater_bye_assignee,
            unplayed_games_rank_dict=self._unplayed_games_rank_dict,
        )

    def get_bye_assignee(self) -> Player | None:
        """Return the bye assignee once pairing has finished."""
        if len(self._mdp_list) == 0:
            return None
        return self._mdp_list[0]

    def apply_pairings(
        self, player_pairs: list[tuple[Player, Player]], provisional_matching: dict[Player, Player]
    ) -> None:
        """Remove the paired players and update the current bracket accordingly."""
        paired_players = {player for pair in player_pairs for player in pair}
        candidates = self._mdp_list + self._get_resident_list()

        # Unpaired players from the current bracket will be MDPs in the next bracket.
        self._mdp_list = [player for player in candidates if player not in paired_players]
        self._index += 1

        self._single_downfloater_bye_assignee = self._updated_single_downfloater_bye_assignee(provisional_matching)
        self._assign_roles()
