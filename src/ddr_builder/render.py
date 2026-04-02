from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import TEMPLATES_DIR
from .models import DDRReport


def render_outputs(report: DDRReport, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    _render_json(report, output_dir / "report.json")
    _render_html(report, output_dir / "report.html")


def _render_json(report: DDRReport, output_path: Path) -> None:
    output_path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")


def _render_html(report: DDRReport, output_path: Path) -> None:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("report.html.j2")
    html = template.render(report=report.to_dict())
    output_path.write_text(html, encoding="utf-8")
