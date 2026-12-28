from pathlib import Path

import pytest
import trfparse
from swissbench.dutch.evaluation import evaluate
from swissbench.orchestration.engines import BbpPairingsEngine
from swissbench.orchestration.testing import check_optimality
from swissbench.orchestration.tournaments import RandomTournamentGenerator, TournamentManager

from py4swiss.common import PairingError
from py4swiss.common.tournament import has_required_values
from py4swiss.dutch import Engine as DutchEngine
from tests.helpers.py4swiss_engine import Py4SwissEngine

DATA_DIRECTORY = Path(__file__).parent / "data"


@pytest.mark.seed(3252)
def test_simple(tournament_manager: TournamentManager) -> None:
    """Compare to bbpPairngs for tournaments with simple conditions."""
    engines = [BbpPairingsEngine("dutch"), Py4SwissEngine("dutch")]

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(6236)
def test_acceleration(tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator) -> None:
    """Compare to bbpPairngs for tournaments with accelerated rounds."""
    engines = [BbpPairingsEngine("dutch"), Py4SwissEngine("dutch")]
    tournament_generator.config.acceleration_rate = 0.5

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(9824)
def test_forbidden_pairs(
    tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator
) -> None:
    """Compare to bbpPairngs for tournaments with forbidden pairs."""
    engines = [BbpPairingsEngine("dutch"), Py4SwissEngine("dutch")]
    tournament_generator.config.forbidden_group_count_range = (1, 5)

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=5, timeout=1)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


@pytest.mark.seed(4289)
def test_many_rounds(tournament_manager: TournamentManager, tournament_generator: RandomTournamentGenerator) -> None:
    """Compare to bbpPairngs for tournaments with a lot of rounds in relation to the number of participants."""
    engines = [BbpPairingsEngine("dutch"), Py4SwissEngine("dutch")]
    tournament_generator.config.round_range = (99, 99)
    tournament_generator.config.player_range = (99, 99)

    evaluations = check_optimality(evaluate, engines, tournament_manager=tournament_manager, tournaments=1, timeout=3)

    assert all(attempts.perfect for attempts in evaluations["py4swiss"].values())


def test_rare_situations() -> None:
    """Compare to bbpPairngs for rare situations that might not come up in regular testing."""
    bbp_pairings = BbpPairingsEngine("dutch")
    py4swiss = Py4SwissEngine("dutch")

    input_file = DATA_DIRECTORY / "dutch_top_bracket_downfloat_bye.trf"

    pairings_1 = py4swiss(input_file, timeout=1)
    pairings_2 = bbp_pairings(input_file, timeout=1)

    assert pairings_1 == pairings_2

    input_file = DATA_DIRECTORY / "dutch_top_bracket_single_downfloat_bye.trf"

    pairings_1 = py4swiss(input_file, timeout=1)
    pairings_2 = bbp_pairings(input_file, timeout=1)

    assert pairings_1 == pairings_2

    input_file = DATA_DIRECTORY / "dutch_e2_both_absolute_higher_favored.trf"

    pairings_1 = py4swiss(input_file, timeout=1)
    pairings_2 = bbp_pairings(input_file, timeout=1)

    assert pairings_1 == pairings_2

    input_file = DATA_DIRECTORY / "dutch_e2_both_absolute_lower_favored.trf"

    pairings_1 = py4swiss(input_file, timeout=1)
    pairings_2 = bbp_pairings(input_file, timeout=1)

    assert pairings_1 == pairings_2


def test_no_legal_pairing() -> None:
    """Test whether trying to generate pairings for TRF files with no legal pairings throws pairing errors."""
    input_file = DATA_DIRECTORY / "no_legal_pairings.trf"
    trf = trfparse.load(input_file)

    assert has_required_values(trf)

    with pytest.raises(PairingError):
        DutchEngine.generate_pairings(trf)

    input_file = DATA_DIRECTORY / "no_legal_pairings_odd.trf"
    trf = trfparse.load(input_file)

    assert has_required_values(trf)

    with pytest.raises(PairingError):
        DutchEngine.generate_pairings(trf)
