import argparse
from pathlib import Path
from typing import TYPE_CHECKING

from trfparse import TrfError, load, validate

from py4swiss.burstein import Engine as BursteinEngine
from py4swiss.common.tournament import has_required_values
from py4swiss.dubov import Engine as DubovEngine
from py4swiss.dutch import Engine as DutchEngine

if TYPE_CHECKING:
    from py4swiss.common import PairingEngine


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

    return parser.parse_args()


def main() -> None:
    """Generate pairings according to the provided specifications."""
    args = parse_args()

    engine: type[PairingEngine]
    match args.engine:
        case "burstein":
            engine = BursteinEngine
        case "dubov":
            engine = DubovEngine
        case "dutch":
            engine = DutchEngine
        case _:
            error_message = f"Invalid pairing engine '{args.engine}'"
            raise ValueError(error_message)

    trf = load(args.trf)
    validate(trf)

    if not has_required_values(trf):
        error_message = "Missing round number or initial color"
        raise TrfError(error_message)

    pairings = engine.generate_pairings(trf)
    engine.write_pairings_to_file(pairings, args.pairings)
