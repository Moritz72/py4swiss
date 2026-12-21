from collections.abc import Sequence
from typing import Generic, TypeVar

from py4swiss.common import ColorPreferenceSide, PairingError
from py4swiss.dynamicuint import DynamicUint
from py4swiss.matching.color_criterion import ColorCriterion
from py4swiss.matching.pairing_checker import PairingChecker
from py4swiss.matching.player_protocol import PlayerProtocol
from py4swiss.matching.quality_criterion import QualityCriterion
from py4swiss.matching_computer import ComputerDutchOptimality

P = TypeVar("P", bound=PlayerProtocol)


class Matcher(Generic[P]):
    """
    A class aiding in the pairing process for the brackets of a round.

    The graph is built only once for all players. Pairing a bracket then only requires to update the edge weights of
    the graph, see set_up_bracket. Since the weight of an edge only depends on the two players, their roles and the
    quality criteria, only the edges of players whose role changed need to be recomputed. Edges of players far away
    from the current bracket are not updated at all.
    """

    def __init__(
        self,
        players: list[P],
        pairing_checker: PairingChecker[P],
        quality_criteria: Sequence[QualityCriterion[P]],
        color_criteria: Sequence[ColorCriterion[P]],
        extra_bits: int,
    ) -> None:
        """
        Set up a new matcher.

        Which players are allowed to be paired with each other according to the absolute criteria does not depend on the
        bracket and is thus determined only once. The same holds for the quality criteria, which is why the graph can
        be created right away.
        """
        self._players = players
        self._quality_criteria = quality_criteria
        self._color_criteria = color_criteria
        self._extra_bits = extra_bits

        self._len = len(self._players)
        self._index_dict_reverse = dict(enumerate(self._players))
        self._index_dict = {player: i for i, player in self._index_dict_reverse.items()}

        self._allowed = [[False] * self._len for _ in range(self._len)]
        for i, player_1 in enumerate(self._players):
            for j in range(i + 1, self._len):
                allowed = pairing_checker.is_allowed(player_1, self._players[j])
                self._allowed[i][j] = allowed
                self._allowed[j][i] = allowed

        # The graph contains exactly one vertex for each player and no edges yet.
        self._max_weight = self._get_max_weight()
        self._zero_weight = self._max_weight & 0
        self._weights = [[self._zero_weight] * self._len for _ in range(self._len)]
        self._computer = ComputerDutchOptimality(self._len, self._max_weight)
        for _ in range(self._len):
            self._computer.add_vertex()

        # Vertices (by index) of the players of the current bracket together with their roles
        self._active: list[int] = []
        self._roles: dict[int, int] = {}

        # The weights from the quality criteria for the edges between active players and the edges modified since
        self._base_weights: dict[tuple[int, int], DynamicUint] = {}
        self._modified: set[tuple[int, int]] = set()

        self.matching: dict[P, P] = {}

    def set_up_bracket(self, players: list[P], frozen: Sequence[P]) -> None:
        """
        Prepare the matcher for pairing a bracket by updating the weights of the graph.

        The given players are the ones still to be paired in the given order, which includes the players of the current
        bracket as well as all remaining ones. The weights of the edges between them are determined by the quality
        criteria, while all edges to any other player are removed.

        The given frozen players are the ones too far away from the current bracket to influence its pairing, beyond
        having to remain pairable. Once the edges of these players have been set up, they are not recomputed anymore.
        """
        active = [self._get_index(player) for player in players]
        roles = {i: player.role for i, player in zip(active, players, strict=True)}
        frozen_indices = {self._get_index(player) for player in frozen}

        # Remove the edges of players who are no longer part of the pairing.
        for i in set(self._active).difference(active):
            for k in range(self._len):
                self._remove_weight(i, k)

        # Players with an unchanged role have unchanged weights to each other.
        changed = {i for i in active if self._roles.get(i) != roles[i]}
        self._active = active
        self._roles = roles

        # Update the weights of the edges between the remaining players. Edges of players who are not allowed to be
        # paired with each other never have a weight.
        for a, i in enumerate(active):
            for b in range(a + 1, len(active)):
                j = active[b]
                if not self._allowed[i][j]:
                    continue

                key = (min(i, j), max(i, j))
                stale = (i in frozen_indices or j in frozen_indices) and key in self._base_weights
                if not stale and (i in changed or j in changed):
                    self._base_weights[key] = self._get_weight(players[a], players[b])
                elif key not in self._modified:
                    continue

                # Weights are modified in place, so the base weight must not be handed out.
                self._set_weight(i, j, DynamicUint(self._base_weights[key]))
        self._modified.clear()

        self.update_matching()

        # Check whether the round pairing can be completed.
        if len(players) % 2 == 0 and any(self.matching[player] == player for player in players):
            error_message = "Round can not be paired."
            raise PairingError(error_message)

    def _get_index(self, player: P) -> int:
        """Return the vertex index of the given player."""
        return self._index_dict[player]

    def _get_player(self, index: int) -> P:
        """Return the player for the given vertex index."""
        return self._index_dict_reverse[index]

    def _set_weight(self, i: int, j: int, weight: DynamicUint) -> None:
        """Set the edge weight between the vertices with the given indices to the given weight."""
        self._weights[i][j] = weight
        self._weights[j][i] = weight
        self._modified.add((min(i, j), max(i, j)))
        self._computer.set_edge_weight(i, j, weight)

    def _remove_weight(self, i: int, j: int) -> None:
        """Remove the edge between the vertices with the given indices."""
        weight = self._weights[i][j]

        # An edge weight of zero counts as no edge.
        if not bool(weight):
            return

        weight &= 0
        self._modified.add((min(i, j), max(i, j)))
        self._computer.set_edge_weight(i, j, weight)

    def _get_max_weight(self) -> DynamicUint:
        """
        Return a weight large enough to hold all quality criteria.

        Additionally, this also includes some space for transpositions.
        """
        weight = DynamicUint(1)

        # Bit for ensuring completion of the round pairing.
        weight.shift_grow(1)

        # Bits for quality criteria.
        for criterion in self._quality_criteria:
            weight.shift_grow(criterion.shift)

        # Extra bits
        weight.shift_grow(self._extra_bits)

        # Margin for the matching routine.
        weight.shift_grow(2)

        # Set all bits to 1.
        weight >>= 1
        weight -= (weight & 0) | 1

        return weight

    def _get_weight(self, player_1: P, player_2: P) -> DynamicUint:
        """Return a weight containing all quality criteria."""
        # Give each edge a weight to maximize the number of matched pairs.
        weight = DynamicUint(self._zero_weight)
        weight |= 1

        # Add the individual quality criteria weights from most important to least important and shift in order to not
        # overwrite any previously set bits. The shift amount is such that, even for the sum of all weights of a given
        # round pairing, the values of a quality criterion with lower importance can not overflow to parts reserved for
        # a criterion with higher importance.
        for criterion in self._quality_criteria:
            weight <<= criterion.shift
            weight += criterion.get_weight(player_1, player_2, self._zero_weight)

        # Extra bits
        weight <<= self._extra_bits

        return weight

    def add_to_weight(self, player_1: P, player_2: P, value: int) -> None:
        """Add the given integer value to the edge weight between the given players."""
        i, j = self._get_index(player_1), self._get_index(player_2)

        # An edge weight of zero counts as no edge.
        if not bool(self._weights[i][j]):
            return

        # Since weights can not be negative, the sign of the given value needs to be taken special care of.
        weight = self._zero_weight | abs(value)
        if value > 0:
            self._set_weight(i, j, self._weights[i][j] + weight)
        else:
            self._set_weight(i, j, self._weights[i][j] - weight)

    def add_to_weights(self, player: P, player_list: list[P], value: int, *, increment: bool = False) -> None:
        """
        Add the given value to each edge weight between the given player and any player in the given list in order.

        The value can optionally be incremented by 1 after each addition.
        """
        for other in player_list:
            self.add_to_weight(player, other, value)
            value += int(increment)

    def remove_weight(self, player_1: P, player_2: P) -> None:
        """Remove the edge between the given players."""
        i, j = self._get_index(player_1), self._get_index(player_2)
        self._remove_weight(i, j)

    def remove_weights(self, player: P, player_list: list[P]) -> None:
        """Remove each edge between the given player and any player in the given list."""
        for other in player_list:
            self.remove_weight(player, other)

    def update_matching(self) -> None:
        """Compute a new matching efficiently by only considering vertices which were marked as updated."""
        self._computer.compute_matching()
        matching = self._computer.get_matching()

        self.matching = {self._get_player(i): self._get_player(matching[i]) for i in self._active}

    def finalize_match(self, player_1: P, player_2: P) -> None:
        """Finalize the fact that the given player are to be paired with one another."""
        i, j = self._get_index(player_1), self._get_index(player_2)

        # Removing all edges between the given players and any other players besides one another will force the matching
        # algorithm to match the given players with each other.
        for k in range(self._len):
            self._remove_weight(i, k)
            self._remove_weight(j, k)
        self._set_weight(i, j, DynamicUint(self._max_weight))

    def get_player_pair(self, player_1: P, player_2: P) -> tuple[P, P]:
        """
        Return a tuple of the given players.

        The first player in the tuple is to receive the white pieces and the second player the black pieces in adherence
        to the color criteria.
        """
        i = 0
        player_1_color = ColorPreferenceSide.NONE

        # Evaluate the color criteria order until one is conclusive.
        while player_1_color == ColorPreferenceSide.NONE:
            player_1_color = self._color_criteria[i].evaluate(player_1, player_2)
            i += 1

        match player_1_color:
            case ColorPreferenceSide.WHITE:
                return player_1, player_2
            case ColorPreferenceSide.BLACK:
                return player_2, player_1
            case _:  # pragma: no cover
                error_message = "Unreachable code reached"
                raise AssertionError(error_message)
