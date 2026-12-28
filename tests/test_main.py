import sys
from pathlib import Path

import pytest

from py4swiss.main import main

DATA_DIRECTORY = Path(__file__).parent / "data"


def test_success(tmp_path: Path) -> None:
    """Test running py4swiss successfully."""
    trf_file = DATA_DIRECTORY / "javafo_example.trf"
    pairings_file = tmp_path / "pairings.txt"

    sys.argv = ["py4swiss", "-e", "dutch", "-t", str(trf_file), "-p", str(pairings_file)]

    assert main() == 0


def test_pairing_error(tmp_path: Path) -> None:
    """Test running py4swiss with a pairing error."""
    trf_file = DATA_DIRECTORY / "no_legal_pairings.trf"
    pairings_file = tmp_path / "pairings.txt"

    sys.argv = ["py4swiss", "-e", "dutch", "-t", str(trf_file), "-p", str(pairings_file)]

    assert main() == 1


def test_input_error(tmp_path: Path) -> None:
    """Test whether py4swiss with an input error."""
    trf_file = DATA_DIRECTORY / "javafo_example.trf"
    pairings_file = tmp_path / "pairings.txt"
    sys.argv = ["py4swiss", "-e", "knockout", "-t", str(trf_file), "-p", str(pairings_file)]

    assert main() == 2

    trf_file = DATA_DIRECTORY / "wrong_score_total.trf"
    pairings_file = tmp_path / "pairings.txt"
    sys.argv = ["py4swiss", "-e", "dutch", "-t", str(trf_file), "-p", str(pairings_file)]

    assert main() == 2

    trf_file = DATA_DIRECTORY / "no_rounds.trf"
    pairings_file = tmp_path / "pairings.txt"
    sys.argv = ["py4swiss", "-e", "dutch", "-t", str(trf_file), "-p", str(pairings_file)]

    assert main() == 2
