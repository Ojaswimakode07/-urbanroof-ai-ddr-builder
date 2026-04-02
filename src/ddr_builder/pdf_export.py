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
    align: int = 0,
) -> None:
    page.insert_textbox(rect, text, fontsize=size, fontname="helv", color=color, lineheight=1.2, align=align)


def _clean_text(value: Any) -> str:
    text = str(value or "Not Available").replace("\n", " ").strip()
    while "  " in text:
        text = text.replace("  ", " ")
    return text


def _truncate(text: str, limit: int) -> str:
    text = _clean_text(text)
    if len(text) <= limit:
        return text
    clipped = text[: limit - 3].rsplit(" ", 1)[0].strip()
    return (clipped or text[: limit - 3]).rstrip(" ,.;:") + "..."


def _top_items(values: list[Any], *, count: int, limit: int) -> list[str]:
    items: list[str] = []
    for value in values:
        cleaned = _truncate(_clean_text(value), limit)
        if cleaned and cleaned not in items and cleaned != "Not Available":
            items.append(cleaned)
        if len(items) >= count:
            break
    return items or ["Not Available"]


def build_submission_pdf_bytes(report: dict[str, Any]) -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)

    page.draw_rect(fitz.Rect(0, 0, 595, 842), fill=(0.985, 0.985, 0.995), color=(0.985, 0.985, 0.995))
    page.draw_rect(fitz.Rect(28, 26, 567, 128), color=(0.15, 0.28, 0.58), fill=(0.15, 0.28, 0.58))
    page.draw_rect(fitz.Rect(28, 128, 567, 136), color=(0.9, 0.67, 0.24), fill=(0.9, 0.67, 0.24))

    _add_wrapped_text(page, "Detailed Diagnostic Report", fitz.Rect(48, 44, 545, 74), size=23, color=(1, 1, 1))
    _add_wrapped_text(
        page,
        "One-page summary generated from the uploaded inspection and thermal reports",
        fitz.Rect(48, 78, 545, 106),
        size=11,
        color=(0.92, 0.95, 1),
    )

    summaries = _top_items(report.get("property_issue_summary", []), count=3, limit=120)
    observations = report.get("area_wise_observations", [])[:3]

    y = 160
    _add_wrapped_text(page, "Key Issues", fitz.Rect(42, y, 220, y + 22), size=14, color=(0.15, 0.28, 0.58))
    y += 28
    for index, item in enumerate(summaries, start=1):
        bullet_rect = fitz.Rect(44, y + 2, 60, y + 20)
        text_rect = fitz.Rect(64, y, 546, y + 38)
        page.draw_circle(fitz.Point(52, y + 10), 7, color=(0.9, 0.67, 0.24), fill=(0.9, 0.67, 0.24))
        _add_wrapped_text(page, str(index), bullet_rect, size=8, color=(1, 1, 1), align=1)
        _add_wrapped_text(page, item, text_rect, size=10, color=(0.18, 0.2, 0.29))
        y += 42

    table_top = 314
    page.draw_rect(fitz.Rect(36, table_top, 559, 352), color=(0.86, 0.89, 0.95), fill=(0.86, 0.89, 0.95))
    _add_wrapped_text(page, "Priority Findings", fitz.Rect(48, table_top + 10, 220, table_top + 28), size=14, color=(0.15, 0.28, 0.58))

    header_top = 362
    page.draw_rect(fitz.Rect(36, header_top, 559, header_top + 28), color=(0.15, 0.28, 0.58), fill=(0.15, 0.28, 0.58))
    columns = [
        ("Area", 48, 118),
        ("Issue", 140, 318),
        ("Severity", 340, 85),
        ("Action", 430, 117),
    ]
    for title, left, width in columns:
        _add_wrapped_text(page, title, fitz.Rect(left, header_top + 7, left + width, header_top + 22), size=9, color=(1, 1, 1))

    row_top = 390
    row_height = 92
    fill_colors = [(1, 1, 1), (0.97, 0.98, 1)]

    for index in range(3):
        top = row_top + index * row_height
        bottom = top + row_height
        page.draw_rect(fitz.Rect(36, top, 559, bottom), color=(0.88, 0.9, 0.95), fill=fill_colors[index % 2])

        if index < len(observations):
            obs = observations[index]
            area = _truncate(obs.get("area", "Not Available"), 18)
            issue = _truncate(obs.get("observation", "Not Available"), 95)
            severity = _truncate(obs.get("severity", {}).get("level", "Not Available"), 20)
            actions = _top_items(obs.get("recommended_actions", []), count=1, limit=70)[0]
        else:
            area = issue = severity = actions = "Not Available"

        _add_wrapped_text(page, area, fitz.Rect(48, top + 10, 128, bottom - 8), size=10, color=(0.18, 0.2, 0.29))
        _add_wrapped_text(page, issue, fitz.Rect(140, top + 10, 328, bottom - 8), size=9, color=(0.18, 0.2, 0.29))
        _add_wrapped_text(page, severity, fitz.Rect(340, top + 10, 418, bottom - 8), size=9, color=(0.18, 0.2, 0.29), align=1)
        _add_wrapped_text(page, actions, fitz.Rect(430, top + 10, 548, bottom - 8), size=9, color=(0.18, 0.2, 0.29))

    footer_top = 684
    page.draw_rect(fitz.Rect(36, footer_top, 559, 792), color=(0.95, 0.94, 0.9), fill=(0.95, 0.94, 0.9))
    _add_wrapped_text(page, "Recommended Next Step", fitz.Rect(48, footer_top + 12, 250, footer_top + 30), size=13, color=(0.45, 0.31, 0.07))

    next_steps: list[str] = []
    for obs in observations:
        next_steps.extend(obs.get("recommended_actions", []))
    next_steps.extend(report.get("additional_notes", []))
    concise_steps = _top_items(next_steps, count=3, limit=120)

    step_y = footer_top + 40
    for step in concise_steps:
        _add_wrapped_text(page, f"- {step}", fitz.Rect(50, step_y, 545, step_y + 24), size=10, color=(0.24, 0.2, 0.14))
        step_y += 24

    _add_wrapped_text(
        page,
        "Prepared for submission. Full structured details remain available in report.json and report.html.",
        fitz.Rect(48, 800, 548, 820),
        size=8,
        color=(0.42, 0.45, 0.52),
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
