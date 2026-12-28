import pytest
from swissbench.orchestration.tournaments import (
    RandomResultGenerator,
    RandomTournamentGenerator,
    TournamentManager,
)


@pytest.fixture
def tournament_generator(request: pytest.FixtureRequest) -> RandomTournamentGenerator:
    """Return the tournament manager."""
    marker = request.node.get_closest_marker("seed")
    seed = marker.args[0]
    return RandomTournamentGenerator(seed=seed)


@pytest.fixture
def result_generator(request: pytest.FixtureRequest) -> RandomResultGenerator:
    """Return the tournament manager."""
    marker = request.node.get_closest_marker("seed")
    seed = marker.args[0]
    return RandomResultGenerator(seed=seed)


@pytest.fixture
def tournament_manager(
    tournament_generator: RandomTournamentGenerator, result_generator: RandomResultGenerator
) -> TournamentManager:
    """Return the tournament manager."""
    return TournamentManager(tournament_generator=tournament_generator, result_generator=result_generator)
