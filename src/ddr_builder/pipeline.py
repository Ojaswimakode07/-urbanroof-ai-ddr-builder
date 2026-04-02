from __future__ import annotations

from pathlib import Path

from .config import Settings
from .extractors import extract_document
from .models import DDRReport
from .render import render_outputs
from .synthesis import build_report


def generate_ddr(
    inspection_pdf: str,
    thermal_pdf: str,
    output_dir: str | Path = "output",
    settings: Settings | None = None,
) -> DDRReport:
    output_path = Path(output_dir)
    assets_dir = output_path / "assets"
    config = settings or Settings()

    inspection_doc = extract_document(inspection_pdf, "inspection", assets_dir)
    thermal_doc = extract_document(thermal_pdf, "thermal", assets_dir)
    report = build_report(inspection_doc, thermal_doc, config)
    render_outputs(report, output_path)
    return report
