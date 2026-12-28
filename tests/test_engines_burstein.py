from pathlib import Path

import pytest
import trfparse
from swissbench.common.evaluation import Evaluation
from swissbench.common.pairing import Pairings
from swissbench.common.trf import Trf
from swissbench.orchestration.testing import check_optimality
from swissbench.orchestration.tournaments import RandomTournamentGenerator, TournamentManager

from py4swiss.burstein import Engine as BursteinEngine
from py4swiss.common import PairingError
from py4swiss.common.tournament import has_required_values
from tests.helpers.py4swiss_engine import Py4SwissEngine

DATA_DIRECTORY = Path(__file__).parent / "data"


def evaluate(numbered_pairings: dict[str, Pairings[int] | None], *, trf: Trf) -> dict[str, Evaluation]:  # noqa: ARG001
    """Return a dummy evaluation."""
    return {engine: {} for engine in numbered_pairings}


@pytest.mark.seed(8752)
def test_simple(tournament_manager: TournamentManager) -> None:
    """Test for tournaments with simple conditions."""
    engines = [Py4SwissEngine("burstein")]

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(4892)
def test_acceleration(tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator) -> None:
    """Test for tournaments with accelerated rounds."""
    engines = [Py4SwissEngine("burstein")]
    tournament_generator.config.acceleration_rate = 0.5

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(6236)
def test_forbidden_pairs(
    tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator
) -> None:
    """Test for tournaments with forbidden pairs."""
    engines = [Py4SwissEngine("burstein")]
    tournament_generator.config.forbidden_group_count_range = (1, 5)

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(6457)
def test_many_rounds(tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator) -> None:
    """Test for tournaments with a lot of rounds in relation to the number of participants."""
    engines = [Py4SwissEngine("burstein")]
    tournament_generator.config.round_range = (99, 99)
    tournament_generator.config.player_range = (99, 99)

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=1, timeout=3)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


def test_rare_situations() -> None:
    """Test for rare situations that might not come up in regular testing."""
    py4swiss = Py4SwissEngine("burstein")

    input_file = DATA_DIRECTORY / "burstein_late_entries.trf"

    py4swiss(input_file, timeout=1)

    py4swiss = Py4SwissEngine("burstein")

    input_file = DATA_DIRECTORY / "burstein_late_entries_black.trf"

    py4swiss(input_file, timeout=1)


def test_no_legal_pairing() -> None:
    """Test whether trying to generate pairings for TRF files with no legal pairings throws pairing errors."""
    input_file = DATA_DIRECTORY / "no_legal_pairings.trf"
    trf = trfparse.load(input_file)

    assert has_required_values(trf)

    with pytest.raises(PairingError):
        BursteinEngine.generate_pairings(trf)

    input_file = DATA_DIRECTORY / "no_legal_pairings_odd.trf"
    trf = trfparse.load(input_file)

    assert has_required_values(trf)

    with pytest.raises(PairingError):
        BursteinEngine.generate_pairings(trf)
