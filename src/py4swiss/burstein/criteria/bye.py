from py4swiss.burstein.player import Player
from py4swiss.dynamicuint import DynamicUint


class B3:
    """
    Implementation of the third bye criterion.

    FIDE handbook: "3.1 Pairing-Allocated-Bye Assignment | 3.1.3"
    The pairing-allocated-bye is assigned to the player who has the lowest score.
    """

    def __init__(self, players: list[Player]) -> None:
        """Initialize the instance."""
        # Since only one player can be paired with the bye at the same time, the sum can never be larger than the
        # largest individual weight.
        points_set = {player.points_with_acceleration for player in players}
        self.shift = len(points_set).bit_length()
        self._points_dict = {value: rank for rank, value in enumerate(sorted(points_set, reverse=True))}

    def add_weight(self, player: Player, weight: DynamicUint) -> DynamicUint:
        """Return a weight depending on the score group of the given player."""
        weight <<= self.shift
        weight |= self._points_dict[player.points_with_acceleration]
        return weight


class B4:
    """
    Implementation of fourth bye criterion.

    FIDE handbook: "3.1 Pairing-Allocated-Bye Assignment | 3.1.4"
    The pairing-allocated-bye is assigned to the player who has played the highest number of games.
    """

    def __init__(self, players: list[Player]) -> None:
        """Initialize the instance."""
        # See B.3.
        games_set = {len(player.opponents) for player in players}
        self.shift = len(games_set).bit_length()
        self._games_dict = {value: rank for rank, value in enumerate(sorted(games_set, reverse=True))}

    def add_weight(self, player: Player, weight: DynamicUint) -> DynamicUint:
        """Return a weight depending on the number of games played by the given player."""
        weight <<= self.shift
        weight |= self._games_dict[len(player.opponents)]
        return weight


class B5:
    """
    Implementation of fifth bye criterion.

    FIDE handbook: "3.1 Pairing-Allocated-Bye Assignment | 3.1.5"
    The pairing-allocated-bye is assigned to the player who has the largest TPN (see Article 1.2).
    """

    def __init__(self, players: list[Player]) -> None:
        """Initialize the instance."""
        _sorted_players = sorted(players, key=lambda player: player.number)
        self.shift = len(players).bit_length()
        self._players_dict = {player.number: rank for rank, player in enumerate(_sorted_players)}

    def add_weight(self, player: Player, weight: DynamicUint) -> DynamicUint:
        """Return a weight depending on the starting number of the given player."""
        weight <<= self.shift
        weight |= self._players_dict[player.number]
        return weight
