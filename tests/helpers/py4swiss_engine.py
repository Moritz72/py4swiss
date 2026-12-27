import sys
import tempfile
from pathlib import Path

import typing_extensions
from swissbench.common.pairing import PairingNumbers
from swissbench.orchestration.engines import EngineWrapper

from py4swiss.common import PairingError
from py4swiss.main import main


class Py4SwissEngine(EngineWrapper):
    """Engine wrapper for py4swiss."""

    name = "py4swiss"
    methods = frozenset({"dutch", "dubov", "burstein"})

    @typing_extensions.override
    def __call__(self, trf_file: Path, *, timeout: float) -> list[PairingNumbers]:
        """Generate pairings for the given TRF file."""
        with tempfile.TemporaryDirectory() as tmp:
            pairings_file = Path(tmp) / "pairings.txt"

            try:
                sys.argv = ["py4swiss", "-e", self._method, "-t", str(trf_file), "-p", str(pairings_file)]
                main()
            except PairingError:
                return []

            return PairingNumbers.from_file(pairings_file)
