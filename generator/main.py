"""Entry point stub for the Meridian dataset generator.

Later phases (generators, relationships, attack_paths, serializer, validator)
will be wired in here. For now this only parses the CLI and echoes the
resolved configuration so the skeleton is runnable end-to-end.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from generator import config


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m generator.main",
        description=(
            "Generate a synthetic Active Directory dataset for "
            f"{config.COMPANY_NAME} in SharpHound v2 JSON format."
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("./output"),
        help="Output directory for the 7 SharpHound JSON files (default: ./output).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=config.DEFAULT_SEED,
        help=f"Random seed for reproducible output (default: {config.DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="Scale factor for population counts (e.g. 0.1 = 10%% for quick tests).",
    )
    parser.add_argument(
        "--validate-only",
        type=Path,
        default=None,
        metavar="PATH",
        help="Skip generation; re-validate attack paths in an existing output directory.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    print(f"{config.COMPANY_NAME} dataset generator (skeleton)")
    print(f"  domain         : {config.DOMAIN_NAME}")
    print(f"  domain SID     : {config.DOMAIN_SID}")
    print(f"  output         : {args.output}")
    print(f"  seed           : {args.seed}")
    print(f"  scale          : {args.scale}")
    print(f"  validate-only  : {args.validate_only}")
    print(f"  verbose        : {args.verbose}")
    print()
    print("Generation phases are not wired in yet -- this is the skeleton commit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
