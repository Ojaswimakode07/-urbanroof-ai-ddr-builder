from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import fitz


PageColor = tuple[float, float, float]


def _add_wrapped_text(
    page: fitz.Page,
    text: str,
    rect: fitz.Rect,
    *,
    size: int = 11,
    color: PageColor = (0.2, 0.2, 0.3),
) -> None:
    page.insert_textbox(rect, text, fontsize=size, fontname="helv", color=color, lineheight=1.35)


def build_submission_pdf_bytes(report: dict[str, Any]) -> bytes:
    doc = fitz.open()

    page = doc.new_page(width=595, height=842)
    page.draw_rect(fitz.Rect(32, 28, 563, 120), color=(0.56, 0.47, 0.97), fill=(0.56, 0.47, 0.97))
    _add_wrapped_text(page, "UrbanRoof AI DDR Builder", fitz.Rect(52, 48, 540, 72), size=22, color=(1, 1, 1))
    _add_wrapped_text(page, "Generated Detailed Diagnostic Report", fitz.Rect(52, 78, 540, 104), size=13, color=(0.97, 0.95, 1))

    y = 145

    def ensure_space(height_needed: int = 120) -> None:
        nonlocal page, y
        if y + height_needed > 790:
            page = doc.new_page(width=595, height=842)
            y = 42

    def section(title: str, lines: list[str]) -> None:
        nonlocal y
        ensure_space(80 + 18 * max(1, len(lines)))
        page.draw_rect(fitz.Rect(36, y, 559, y + 28), color=(0.94, 0.92, 1), fill=(0.94, 0.92, 1))
        _add_wrapped_text(page, title, fitz.Rect(48, y + 6, 545, y + 24), size=13, color=(0.24, 0.19, 0.52))
        y += 40
        block = "\n".join(f"- {line}" for line in lines) if lines else "- Not Available"
        _add_wrapped_text(page, block, fitz.Rect(48, y, 545, y + 140), size=11)
        y += max(55, 16 * (block.count("\n") + 2))

    section("Property Issue Summary", report.get("property_issue_summary", ["Not Available"]))

    for obs in report.get("area_wise_observations", []):
        ensure_space(240)
        page.draw_rect(fitz.Rect(36, y, 559, y + 30), color=(0.96, 0.9, 0.98), fill=(0.96, 0.9, 0.98))
        _add_wrapped_text(
            page,
            f"Area: {obs.get('area', 'Not Available')}",
            fitz.Rect(48, y + 7, 545, y + 24),
            size=13,
            color=(0.38, 0.22, 0.55),
        )
        y += 42

        blocks = [
            ("Observation", [obs.get("observation", "Not Available")]),
            ("Probable Root Cause", [obs.get("probable_root_cause", "Not Available")]),
            (
                "Severity",
                [f"{obs.get('severity', {}).get('level', 'Not Available')}: {obs.get('severity', {}).get('reasoning', 'Not Available')}"],
            ),
            ("Recommended Actions", obs.get("recommended_actions", ["Not Available"])),
            ("Additional Notes", obs.get("additional_notes", ["Not Available"])),
            ("Missing or Unclear Information", obs.get("missing_or_unclear_information", ["Not Available"])),
        ]

        for title, lines in blocks:
            ensure_space(90)
            _add_wrapped_text(page, title, fitz.Rect(48, y, 545, y + 16), size=11, color=(0.47, 0.36, 0.85))
            y += 18
            block = "\n".join(f"- {line}" for line in lines) if lines else "- Not Available"
            _add_wrapped_text(page, block, fitz.Rect(52, y, 545, y + 90), size=10)
            y += max(28, 14 * (block.count("\n") + 2))

        y += 8

    section("Overall Additional Notes", report.get("additional_notes", ["Not Available"]))
    section(
        "Overall Missing or Unclear Information",
        report.get("missing_or_unclear_information", ["Not Available"]),
    )

    return doc.tobytes(garbage=4, deflate=True)


def write_submission_pdf(report: dict[str, Any], output_path: str | Path) -> Path:
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(build_submission_pdf_bytes(report))
    return destination


def write_submission_pdf_from_json(report_json_path: str | Path, output_path: str | Path) -> Path:
    report_data = json.loads(Path(report_json_path).read_text(encoding="utf-8"))
    return write_submission_pdf(report_data, output_path)
