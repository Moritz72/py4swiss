from itertools import groupby

from py4swiss.dutch.player import Player, PlayerRole
from py4swiss.dutch.state import BracketPlayers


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

    def __init__(self, players: list[Player]) -> None:
        """Initialize new brackets."""
        self._brackets: list[list[Player]] = [
            list(group) for score, group in groupby(players, key=lambda p: p.points_with_acceleration)
        ]

        self._index: int = 0
        self._mdp_list: list[Player] = []

        self._assign_roles()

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

    def is_finished(self) -> bool:
        """Check whether all brackets have been exhausted."""
        return self._index == len(self._brackets)

    def get_current_bracket(self) -> BracketPlayers:
        """Return the players of the current bracket."""
        return BracketPlayers(
            mdp_list=self._mdp_list,
            resident_list=self._get_resident_list(),
            lower_list=self._get_lower_list(),
            other_list=self._get_other_list(),
        )

    def get_bye_assignee(self) -> Player | None:
        """Return the bye assignee once pairing has finished."""
        if len(self._mdp_list) == 0:
            return None
        return self._mdp_list[0]

    def apply_pairings(self, player_pairs: list[tuple[Player, Player]]) -> None:
        """Remove the paired players and update the current bracket accordingly."""
        paired_players = {player for pair in player_pairs for player in pair}
        candidates = self._mdp_list + self._get_resident_list()

        # Unpaired players from the current bracket will be MDPs in the next bracket.
        self._mdp_list = [player for player in candidates if player not in paired_players]
        self._index += 1

        self._assign_roles()
