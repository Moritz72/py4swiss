from typing import Protocol, TypeGuard

from trfparse import Acceleration, Color, ForbiddenGroup, Player, Team, Tournament as TrfTournament


class Tournament(Protocol):
    """Tournament with all required values present."""

    name: str
    city: str
    federation: str
    start_date: str
    end_date: str
    player_count: int | None
    rated_player_count: int | None
    team_count: int | None
    tournament_type: str
    chief_arbiter: str
    deputy_arbiters: list[str]
    time_control: str
    round_dates: list[str]
    rounds: int
    initial_color: Color
    pairing_controller: str
    encoded_tournament_type: str
    tie_breaks: str
    standings_tie_breaks: str
    encoded_time_control: str
    board_colors: str
    scoring: dict[str, float]

    players: list[Player]
    teams: list[Team]
    accelerations: list[Acceleration]
    forbidden_groups: list[ForbiddenGroup]

    absent_players: list[int]
    use_ranking_id: bool


def has_required_values(tournament: TrfTournament) -> TypeGuard[Tournament]:
    """Check whether the given tournament defines the required values."""
    return tournament.initial_color is not None and tournament.rounds is not None
