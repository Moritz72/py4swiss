import random
from pathlib import Path

import pytest
import trfparse
from trfparse import Color, ForbiddenGroup

from py4swiss.burstein import Engine as BursteinEngine
from py4swiss.common import PairingError
from py4swiss.common.tournament import has_required_values
from tests.helpers.pairing_engine_clients import Py4SwissBursteinClient
from tests.helpers.pairing_engine_comparers import RandomResultsComparer

DATA_DIRECTORY = Path(__file__).parent / "data"


def test_simple(tmp_path: Path) -> None:
    """Test for tournaments with simple conditions."""
    comparer = RandomResultsComparer(Py4SwissBursteinClient, Py4SwissBursteinClient, tmp_path)

    comparer("small_1", 7, 5321, initial_color=Color.WHITE, rounds=5)
    comparer("small_2", 8, 7351, initial_color=Color.WHITE, rounds=5)
    comparer("small_3", 9, 6712, initial_color=Color.WHITE, rounds=5)

    comparer("medium_1", 33, 1324, initial_color=Color.WHITE, rounds=7)
    comparer("medium_2", 34, 6743, initial_color=Color.WHITE, rounds=7)
    comparer("medium_3", 35, 6235, initial_color=Color.WHITE, rounds=7)

    comparer("large_1", 78, 2352, initial_color=Color.WHITE, rounds=9)
    comparer("large_2", 79, 7453, initial_color=Color.WHITE, rounds=9)
    comparer("large_3", 80, 7754, initial_color=Color.WHITE, rounds=9)


def test_forbidden_pairs(tmp_path: Path) -> None:
    """Test for tournaments with forbidden pairs."""
    comparer = RandomResultsComparer(Py4SwissBursteinClient, Py4SwissBursteinClient, tmp_path)

    numbers_list = ((1, 2), (1, 5), (2, 4), (6, 3))
    forbidden_groups = [ForbiddenGroup(numbers=numbers) for numbers in numbers_list]
    comparer("small", 9, 7523, initial_color=Color.WHITE, rounds=4, forbidden_groups=forbidden_groups)

    numbers_list = ((1, 5), (4, 20), (27, 10), (21, 13), (5, 6), (7, 4), (5, 18), (9, 5), (14, 6), (25, 2))
    forbidden_groups = [ForbiddenGroup(numbers=numbers) for numbers in numbers_list]
    comparer("medium", 27, 6734, initial_color=Color.WHITE, rounds=5, forbidden_groups=forbidden_groups)

    random.seed(0)
    numbers_list = tuple((random.randint(1, 81), random.randint(1, 81)) for _ in range(200))
    forbidden_groups = [ForbiddenGroup(numbers=numbers) for numbers in numbers_list if len(set(numbers)) > 1]
    comparer("large", 81, 7362, initial_color=Color.WHITE, rounds=10, forbidden_groups=forbidden_groups)


def test_rare_situations(tmp_path: Path) -> None:
    """Test rare situations that might not come up in regular testing."""
    input_file = DATA_DIRECTORY / "burstein_late_entries.trf"
    output_file = tmp_path / "burstein_late_entries_pairings.txt"

    Py4SwissBursteinClient.generate_pairings(input_file, output_file)

    input_file = DATA_DIRECTORY / "burstein_late_entries_black.trf"
    output_file = tmp_path / "burstein_late_entries_black_pairings.txt"

    Py4SwissBursteinClient.generate_pairings(input_file, output_file)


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
