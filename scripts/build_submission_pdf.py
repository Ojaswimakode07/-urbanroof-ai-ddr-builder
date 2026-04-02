from __future__ import annotations

import argparse
from pathlib import Path

from src.ddr_builder.pdf_export import write_submission_pdf_from_json


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the submission PDF from a generated report.json file.")
    parser.add_argument("--report-json", default=str(ROOT / "demo_output" / "report.json"), help="Path to report.json")
    parser.add_argument(
        "--output",
        default=str(ROOT / "submission_package" / "generated_ddr_report.pdf"),
        help="Path to the generated submission PDF",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_path = write_submission_pdf_from_json(args.report_json, args.output)
    print(output_path)


if __name__ == "__main__":
    main()
