from __future__ import annotations

import argparse
from pathlib import Path

from .pipeline import generate_ddr


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a DDR report from inspection PDFs.")
    parser.add_argument("--inspection", required=True, help="Path to the inspection PDF")
    parser.add_argument("--thermal", required=True, help="Path to the thermal PDF")
    parser.add_argument("--output", default="output", help="Output directory")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output)
    generate_ddr(args.inspection, args.thermal, output_dir)

    print(f"DDR report generated at: {output_dir / 'report.html'}")
    print(f"Structured JSON generated at: {output_dir / 'report.json'}")


if __name__ == "__main__":
    main()
