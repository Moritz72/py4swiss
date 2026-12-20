import random
from pathlib import Path

import pytest
import trfparse
from trfparse import Acceleration, Color, ForbiddenGroup

from py4swiss.common import PairingError
from py4swiss.common.tournament import has_required_values
from py4swiss.dutch import Engine as DutchEngine
from tests.helpers.pairing_engine_clients import BbpPairingsDutchClient, Py4SwissDutchClient
from tests.helpers.pairing_engine_comparers import (
    RandomResultsComparer,
    RandomResultsComparerWithByes,
    RandomResultsComparerWithForfeits,
    RandomResultsComparerWithShuffle,
)

DATA_DIRECTORY = Path(__file__).parent / "data"


def test_simple(tmp_path: Path) -> None:
    """Compare to bbpPairngs for tournaments with simple conditions."""
    comparer = RandomResultsComparer(Py4SwissDutchClient, BbpPairingsDutchClient, tmp_path)

    comparer("small_1", 7, 3245, initial_color=Color.WHITE, rounds=5)
    comparer("small_2", 8, 4234, initial_color=Color.WHITE, rounds=5)
    comparer("small_3", 9, 2948, initial_color=Color.WHITE, rounds=5)

    comparer("medium_1", 33, 2346, initial_color=Color.WHITE, rounds=7)
    comparer("medium_2", 34, 8568, initial_color=Color.WHITE, rounds=7)
    comparer("medium_3", 35, 4212, initial_color=Color.WHITE, rounds=7)

    comparer("large_1", 78, 3124, initial_color=Color.WHITE, rounds=9)
    comparer("large_2", 79, 6346, initial_color=Color.WHITE, rounds=9)
    comparer("large_3", 80, 8563, initial_color=Color.WHITE, rounds=9)


def test_forfeits(tmp_path: Path) -> None:
    """Compare to bbpPairngs for tournaments with forfeits."""
    comparer = RandomResultsComparerWithForfeits(Py4SwissDutchClient, BbpPairingsDutchClient, tmp_path, 0.2)

    comparer("small", 8, 3543, initial_color=Color.WHITE, rounds=5)
    comparer("medium", 26, 5645, initial_color=Color.WHITE, rounds=6)
    comparer("large", 85, 3244, initial_color=Color.WHITE, rounds=7)


def test_byes(tmp_path: Path) -> None:
    """Compare to bbpPairngs for tournaments with byes."""
    comparer = RandomResultsComparerWithByes(Py4SwissDutchClient, BbpPairingsDutchClient, tmp_path, 0.2)

    comparer("small", 10, 7682, initial_color=Color.WHITE, rounds=4)
    comparer("medium", 27, 4674, initial_color=Color.WHITE, rounds=7)
    comparer("large", 89, 2435, initial_color=Color.WHITE, rounds=8)


def test_configuration(tmp_path: Path) -> None:
    """Compare to bbpPairngs for tournaments with various configurations."""
    comparer = RandomResultsComparerWithShuffle(Py4SwissDutchClient, BbpPairingsDutchClient, tmp_path)

    comparer("small", 7, 6354, initial_color=Color.BLACK, rounds=4)
    comparer("medium", 28, 8632, initial_color=Color.WHITE, rounds=6)
    comparer("large", 75, 9123, initial_color=Color.BLACK, rounds=9)


def test_acceleration(tmp_path: Path) -> None:
    """Compare to bbpPairngs for tournaments with accelerated rounds."""
    comparer = RandomResultsComparer(Py4SwissDutchClient, BbpPairingsDutchClient, tmp_path)

    accelerations = [Acceleration(i + 1, 1, 1) for i in range(3)]
    comparer("small", 6, 7582, initial_color=Color.WHITE, rounds=3, accelerations=accelerations)

    accelerations = [Acceleration(i + 1, 1, 1) for i in range(26)]
    accelerations.extend(Acceleration(i + 1, 2, 1) for i in range(26))
    accelerations.extend(Acceleration(i + 1, 3, 0.5) for i in range(26))
    comparer("medium", 26, 3294, initial_color=Color.WHITE, rounds=5, accelerations=accelerations)

    random.seed(0)
    accelerations = [Acceleration(i + 1, j + 1, random.randint(0, 30) / 10) for i in range(73) for j in range(9)]
    comparer("large", 73, 1245, initial_color=Color.WHITE, rounds=9, accelerations=accelerations)


def test_forbidden_pairs(tmp_path: Path) -> None:
    """Compare to bbpPairngs for tournaments with forbidden pairs."""
    comparer = RandomResultsComparer(Py4SwissDutchClient, BbpPairingsDutchClient, tmp_path)

    numbers_list = ((1, 2), (1, 5), (2, 4), (6, 3))
    forbidden_groups = [ForbiddenGroup(numbers=numbers) for numbers in numbers_list]
    comparer("small", 9, 2389, initial_color=Color.WHITE, rounds=4, forbidden_groups=forbidden_groups)

    numbers_list = ((1, 5), (4, 20), (27, 10), (21, 13), (5, 6), (7, 4), (5, 18), (9, 5), (14, 6), (25, 2))
    forbidden_groups = [ForbiddenGroup(numbers=numbers) for numbers in numbers_list]
    comparer("medium", 27, 4125, initial_color=Color.WHITE, rounds=5, forbidden_groups=forbidden_groups)

    random.seed(0)
    numbers_list = tuple((random.randint(1, 81), random.randint(1, 81)) for _ in range(200))
    forbidden_groups = [ForbiddenGroup(numbers=numbers) for numbers in numbers_list if len(set(numbers)) > 1]
    comparer("large", 81, 5723, initial_color=Color.WHITE, rounds=10, forbidden_groups=forbidden_groups)


def test_many_rounds(tmp_path: Path) -> None:
    """Compare to bbpPairngs for tournaments with a lot of rounds in relation to the number of participants."""
    comparer = RandomResultsComparer(Py4SwissDutchClient, BbpPairingsDutchClient, tmp_path)

    comparer("small", 6, 4376, initial_color=Color.WHITE, rounds=4)
    comparer("medium", 31, 9323, initial_color=Color.WHITE, rounds=29)
    comparer("large", 99, 5345, initial_color=Color.WHITE, rounds=97)


def test_rare_situations(tmp_path: Path) -> None:
    """Compare to bbpPairngs for rare situations that might not come up in regular testing."""
    input_file = DATA_DIRECTORY / "dutch_d2_criterion_d.trf"
    output_file_1 = tmp_path / "dutch_d2_criterion_d_pairings_1.txt"
    output_file_2 = tmp_path / "dutch_d2_criterion_d_pairings_2.txt"

    pairings_1 = Py4SwissDutchClient.generate_pairings(input_file, output_file_1)
    pairings_2 = BbpPairingsDutchClient.generate_pairings(input_file, output_file_2)

    assert pairings_1 == pairings_2

    input_file = DATA_DIRECTORY / "dutch_e2_both_absolute_higher_favored.trf"
    output_file_1 = tmp_path / "dutch_e2_both_absolute_higher_favored_pairings_1.txt"
    output_file_2 = tmp_path / "dutch_e2_both_absolute_higher_favored_pairings_2.txt"

    pairings_1 = Py4SwissDutchClient.generate_pairings(input_file, output_file_1)
    pairings_2 = BbpPairingsDutchClient.generate_pairings(input_file, output_file_2)

    assert pairings_1 == pairings_2

    input_file = DATA_DIRECTORY / "dutch_e2_both_absolute_lower_favored.trf"
    output_file_1 = tmp_path / "dutch_e2_both_absolute_lower_favored_pairings_1.txt"
    output_file_2 = tmp_path / "dutch_e2_both_absolute_lower_favored_pairings_2.txt"

    pairings_1 = Py4SwissDutchClient.generate_pairings(input_file, output_file_1)
    pairings_2 = BbpPairingsDutchClient.generate_pairings(input_file, output_file_2)

    assert pairings_1 == pairings_2


def test_no_legal_pairing() -> None:
    """Test whether trying to generate pairings for TRF files with no legal pairings throws pairing errors."""
    input_file = DATA_DIRECTORY / "no_legal_pairings.trf"
    trf = trfparse.load(input_file)

    assert has_required_values(trf)

    with pytest.raises(PairingError):
        DutchEngine.generate_pairings(trf)
