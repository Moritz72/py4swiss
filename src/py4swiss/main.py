import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from trfparse import TrfError, load, validate

from py4swiss.burstein import Engine as BursteinEngine
from py4swiss.common import PairingError
from py4swiss.common.tournament import has_required_values
from py4swiss.dubov import Engine as DubovEngine
from py4swiss.dutch import Engine as DutchEngine
from py4swiss.dutch_fast import Engine as DutchFastEngine

if TYPE_CHECKING:
    from py4swiss.common import PairingEngine

OK = 0
PAIRING_ERROR = 1
INPUT_ERROR = 2


def parse_args() -> argparse.Namespace:
    """Parse the provided arguments."""
    parser = argparse.ArgumentParser(
        prog="py4swiss",
        description="Produce a round pairing for the specified Swiss tournament TRF.",
    )

    parser.add_argument(
        "-t",
        "--trf",
        type=Path,
        required=True,
        help="path to the Swiss tournament TRF file containing the tournament standings",
    )

    parser.add_argument(
        "-e",
        "--engine",
        type=str,
        default="dutch",
        help="pairing engine used to generate the pairings (default: dutch)",
    )

    parser.add_argument(
        "-p",
        "--pairings",
        type=Path,
        default="pairings.txt",
        help="path to the output file containing the round pairing (default: pairings.txt)",
    )

    parser.add_argument(
        "-f",
        "--fast",
        action="store_true",
        help="use various performance optimizations (experimental)",
    )

    return parser.parse_args()


def main() -> int:
    """Generate pairings according to the provided specifications."""
    args = parse_args()

    engine: type[PairingEngine]
    match args.engine:
        case "burstein":
            engine = BursteinEngine
        case "dubov":
            engine = DubovEngine
        case "dutch":
            engine = DutchFastEngine if args.fast else DutchEngine
        case _:
            error_message = f"Invalid pairing engine '{args.engine}'"
            print(error_message, file=sys.stderr)
            return INPUT_ERROR

    try:
        trf = load(args.trf)
        validate(trf)
    except TrfError as e:
        print(str(e), file=sys.stderr)
        return INPUT_ERROR

    if not has_required_values(trf):
        error_message = "Missing round number or initial color"
        print(error_message, file=sys.stderr)
        return INPUT_ERROR

    try:
        pairings = engine.generate_pairings(trf)
    except PairingError as e:
        print(str(e), file=sys.stderr)
        return PAIRING_ERROR

    engine.write_pairings_to_file(pairings, args.pairings)
    return OK
