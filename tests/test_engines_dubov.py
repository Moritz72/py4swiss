from pathlib import Path

import pytest
import trfparse
from swissbench.dubov.evaluation import evaluate
from swissbench.orchestration.engines import ChesspairingEngine
from swissbench.orchestration.testing import check_optimality
from swissbench.orchestration.tournaments import RandomTournamentGenerator, TournamentManager

from py4swiss.common import PairingError
from py4swiss.common.tournament import has_required_values
from py4swiss.dubov import Engine as DubovEngine
from tests.helpers.py4swiss_engine import Py4SwissEngine

DATA_DIRECTORY = Path(__file__).parent / "data"


@pytest.mark.seed(5321)
def test_simple(tournament_manager: TournamentManager) -> None:
    """Compare to chesspairing for tournaments with simple conditions."""
    engines = [ChesspairingEngine("dubov"), Py4SwissEngine("dubov")]

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(6453)
def test_acceleration(tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator) -> None:
    """Compare to chesspairing for tournaments with accelerated rounds."""
    engines = [ChesspairingEngine("dubov"), Py4SwissEngine("dubov")]
    tournament_generator.config.acceleration_rate = 0.5

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(9093)
def test_forbidden_pairs(
    tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator
) -> None:
    """Compare to chesspairing for tournaments with forbidden pairs."""
    engines = [ChesspairingEngine("dubov"), Py4SwissEngine("dubov")]
    tournament_generator.config.forbidden_group_count_range = (1, 5)

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(1435)
def test_many_rounds(tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator) -> None:
    """Compare to chesspairing for tournaments with a lot of rounds in relation to the number of participants."""
    engines = [ChesspairingEngine("dubov"), Py4SwissEngine("dubov")]
    tournament_generator.config.round_range = (99, 99)
    tournament_generator.config.player_range = (99, 99)

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=1, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


def test_rare_situations() -> None:
    """Compare to chesspairing for rare situations that might not come up in regular testing."""
    chesspairing = ChesspairingEngine("dubov")
    py4swiss = Py4SwissEngine("dubov")

    input_file = DATA_DIRECTORY / "dubov_bye_for_high_tpn.trf"

    pairings_1 = py4swiss(input_file, timeout=1)
    pairings_2 = chesspairing(input_file, timeout=1)

    assert pairings_1 == pairings_2 or (len(pairings_1) > 0 and len(pairings_2) == 0)


def test_no_legal_pairing() -> None:
    """Test whether trying to generate pairings for TRF files with no legal pairings throws pairing errors."""
    input_file = DATA_DIRECTORY / "no_legal_pairings.trf"
    trf = trfparse.load(input_file)

    assert has_required_values(trf)

    with pytest.raises(PairingError):
        DubovEngine.generate_pairings(trf)

    input_file = DATA_DIRECTORY / "no_legal_pairings_odd.trf"
    trf = trfparse.load(input_file)

    assert has_required_values(trf)

    with pytest.raises(PairingError):
        DubovEngine.generate_pairings(trf)
