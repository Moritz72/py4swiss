from pathlib import Path

import pytest
import trfparse
from trfparse import Color

from py4swiss.common import PairingError
from py4swiss.common.tournament import has_required_values
from py4swiss.dubov import Engine as DubovEngine
from tests.helpers.pairing_engine_clients import CppDubovSystemClient, Py4SwissDubovClient
from tests.helpers.pairing_engine_comparers import RandomResultsComparer

DATA_DIRECTORY = Path(__file__).parent / "data"


def test_simple(tmp_path: Path) -> None:
    """Compare to CPPDubovSystem for tournaments with simple conditions."""
    comparer = RandomResultsComparer(Py4SwissDubovClient, CppDubovSystemClient, tmp_path, strict=False)

    comparer("small_1", 7, 3463, initial_color=Color.WHITE, rounds=5)
    comparer("small_2", 8, 8556, initial_color=Color.WHITE, rounds=5)
    comparer("small_3", 9, 1244, initial_color=Color.WHITE, rounds=5)

    comparer("medium_1", 33, 7434, initial_color=Color.WHITE, rounds=7)
    comparer("medium_2", 34, 9862, initial_color=Color.WHITE, rounds=7)
    comparer("medium_3", 35, 4912, initial_color=Color.WHITE, rounds=7)

    comparer("large_1", 78, 5235, initial_color=Color.WHITE, rounds=9)
    comparer("large_2", 79, 9421, initial_color=Color.WHITE, rounds=9)
    comparer("large_3", 80, 3466, initial_color=Color.WHITE, rounds=9)


def test_configuration(tmp_path: Path) -> None:
    """Compare to CPPDubovSystem for tournaments with various configurations."""
    comparer = RandomResultsComparer(Py4SwissDubovClient, CppDubovSystemClient, tmp_path, strict=False)

    comparer("small", 7, 5325, initial_color=Color.BLACK, rounds=4)
    comparer("medium", 28, 5952, initial_color=Color.WHITE, rounds=6)
    comparer("large", 75, 9389, initial_color=Color.BLACK, rounds=9)


def test_rare_situations(tmp_path: Path) -> None:
    """Test rare situations that might not come up in regular testing."""
    input_file = DATA_DIRECTORY / "dubov_bye_for_high_tpn.trf"
    output_file = tmp_path / "dubov_bye_for_high_tpn_pairings.txt"

    Py4SwissDubovClient.generate_pairings(input_file, output_file)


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
