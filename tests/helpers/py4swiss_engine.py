import sys
import tempfile
from pathlib import Path

import typing_extensions
from swissbench.common.pairing import PairingNumbers
from swissbench.orchestration.engines import EngineWrapper

from py4swiss.main import main


class Py4SwissEngine(EngineWrapper):
    """Engine wrapper for py4swiss."""

    name = "py4swiss"
    methods = frozenset({"dutch", "dubov", "burstein"})

    def __init__(self, method: str, *, fast: bool = True) -> None:
        """Initialize the instance."""
        super().__init__(method)
        self._fast = fast

    @typing_extensions.override
    def __call__(self, trf_file: Path, *, timeout: float) -> list[PairingNumbers]:
        """Generate pairings for the given TRF file."""
        with tempfile.TemporaryDirectory() as tmp:
            pairings_file = Path(tmp) / "pairings.txt"

            sys.argv = ["py4swiss", "-e", self._method, "-t", str(trf_file), "-p", str(pairings_file)]
            if self._fast:
                sys.argv.append("--fast")
            status_code = main()

            if status_code != 0:
                return []
            return PairingNumbers.from_file(pairings_file)
