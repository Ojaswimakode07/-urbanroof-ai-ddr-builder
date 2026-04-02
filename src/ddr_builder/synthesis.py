from __future__ import annotations

import json
import re
from typing import Dict, List

from .config import PROMPTS_DIR, Settings
from .models import (
    AreaObservation,
    DDRReport,
    DocumentExtraction,
    SeverityAssessment,
)


AREA_HINTS = [
    "roof",
    "terrace",
    "ceiling",
    "wall",
    "window",
    "bathroom",
    "kitchen",
    "bedroom",
    "living room",
    "balcony",
    "basement",
    "corridor",
    "exterior",
]

SEVERITY_KEYWORDS = {
    "Critical": ["active leakage", "structural", "unsafe", "severe water ingress"],
    "High": ["water seepage", "moisture intrusion", "high temperature anomaly", "thermal anomaly"],
    "Medium": ["dampness", "crack", "staining", "condensation"],
    "Low": ["minor", "cosmetic", "surface wear"],
}


def build_report(
    inspection_doc: DocumentExtraction,
    thermal_doc: DocumentExtraction,
    settings: Settings,
) -> DDRReport:
    if settings.llm_enabled:
        return _build_with_llm(inspection_doc, thermal_doc, settings)
    return _build_with_heuristics(inspection_doc, thermal_doc)


def _build_with_llm(
    inspection_doc: DocumentExtraction,
    thermal_doc: DocumentExtraction,
    settings: Settings,
) -> DDRReport:
    from openai import OpenAI

    prompt = (PROMPTS_DIR / "ddr_prompt.md").read_text(encoding="utf-8")
    client = OpenAI(api_key=settings.openai_api_key)

    payload = {
        "inspection_report": {
            "text": inspection_doc.full_text,
            "images": [image.image_path for image in inspection_doc.images],
        },
        "thermal_report": {
            "text": thermal_doc.full_text,
            "images": [image.image_path for image in thermal_doc.images],
        },
    }

    response = client.responses.create(
        model=settings.openai_model,
        input=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(payload)},
        ],
    )

    text_output = getattr(response, "output_text", "").strip()
    data = json.loads(text_output)
    return _report_from_dict(data)


def _build_with_heuristics(
    inspection_doc: DocumentExtraction,
    thermal_doc: DocumentExtraction,
) -> DDRReport:
    inspection_points = _extract_points(inspection_doc.full_text)
    thermal_points = _extract_points(thermal_doc.full_text)
    grouped: Dict[str, Dict[str, List[str]]] = {}

    for point in inspection_points:
        area = _infer_area(point)
        grouped.setdefault(area, {"inspection": [], "thermal": []})
        if point not in grouped[area]["inspection"]:
            grouped[area]["inspection"].append(point)

    for point in thermal_points:
        area = _infer_area(point)
        grouped.setdefault(area, {"inspection": [], "thermal": []})
        if point not in grouped[area]["thermal"]:
            grouped[area]["thermal"].append(point)

    observations: List[AreaObservation] = []
    summary: List[str] = []
    report_level_missing: List[str] = []

    for area, evidence in grouped.items():
        combined = evidence["inspection"] + evidence["thermal"]
        if not combined:
            continue

        observation_text = _compose_observation(evidence)
        probable_root_cause = _infer_root_cause(combined)
        severity = _assess_severity(combined)
        recommended_actions = _recommended_actions(combined)
        missing = _find_missing_items(evidence)
        image_refs = _match_images(area, inspection_doc, thermal_doc)

        observations.append(
            AreaObservation(
                area=area,
                observation=observation_text,
                supporting_evidence=evidence["inspection"] or ["Not Available"],
                thermal_findings=evidence["thermal"] or ["Not Available"],
                probable_root_cause=probable_root_cause,
                severity=severity,
                recommended_actions=recommended_actions,
                additional_notes=["Image Not Available"] if not image_refs else [],
                missing_or_unclear_information=missing,
                image_refs=image_refs or ["Image Not Available"],
            )
        )
        summary.append(f"{area}: {observation_text}")

    if not thermal_points:
        report_level_missing.append("Thermal observations: Not Available")
    if not inspection_points:
        report_level_missing.append("Inspection observations: Not Available")

    if not observations:
        observations.append(
            AreaObservation(
                area="Not Available",
                observation="No usable observations could be extracted from the supplied documents.",
                supporting_evidence=["Not Available"],
                thermal_findings=["Not Available"],
                probable_root_cause="Not Available",
                severity=SeverityAssessment(
                    level="Not Available",
                    reasoning="No extractable evidence was found in the documents.",
                ),
                recommended_actions=["Re-upload clearer source documents."],
                additional_notes=[],
                missing_or_unclear_information=["Source content was not extractable."],
                image_refs=["Image Not Available"],
            )
        )

    return DDRReport(
        property_issue_summary=summary or ["Not Available"],
        area_wise_observations=observations,
        additional_notes=[
            "This report was generated from the supplied inspection and thermal documents.",
            "Areas and image links are inferred from extracted document structure.",
        ],
        missing_or_unclear_information=report_level_missing or ["Not Available"],
    )


def _extract_points(text: str) -> List[str]:
    if not text or text == "Not Available":
        return []

    raw_lines = [line.strip(" -•\t") for line in text.splitlines()]
    candidates = [line for line in raw_lines if len(line) > 20]

    normalized: List[str] = []
    seen = set()
    for line in candidates:
        compact = re.sub(r"\s+", " ", line).strip()
        if compact.lower() in seen:
            continue
        seen.add(compact.lower())
        normalized.append(compact)

    return normalized


def _infer_area(text: str) -> str:
    lowered = text.lower()
    for hint in AREA_HINTS:
        if hint in lowered:
            return hint.title()
    return "General"


def _compose_observation(evidence: Dict[str, List[str]]) -> str:
    inspection = evidence["inspection"][:2]
    thermal = evidence["thermal"][:2]
    pieces = []
    if inspection:
        pieces.append("Inspection notes indicate " + "; ".join(inspection))
    if thermal:
        pieces.append("Thermal findings indicate " + "; ".join(thermal))
    return " ".join(pieces) or "Not Available"


def _infer_root_cause(points: List[str]) -> str:
    lowered = " ".join(points).lower()
    if "seepage" in lowered or "damp" in lowered or "leak" in lowered:
        return "Likely moisture ingress through the affected building envelope."
    if "thermal" in lowered or "temperature" in lowered or "hotspot" in lowered:
        return "Likely insulation gap, trapped moisture, or heat transfer anomaly."
    if "crack" in lowered:
        return "Possible material movement, shrinkage, or local structural stress."
    return "Not Available"


def _assess_severity(points: List[str]) -> SeverityAssessment:
    lowered = " ".join(points).lower()
    for level, keywords in SEVERITY_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return SeverityAssessment(
                level=level,
                reasoning=f"Severity marked {level} based on extracted signs: {', '.join(keywords[:2])}.",
            )
    return SeverityAssessment(
        level="Not Available",
        reasoning="The extracted data does not clearly support a confident severity rating.",
    )


def _recommended_actions(points: List[str]) -> List[str]:
    lowered = " ".join(points).lower()
    actions: List[str] = []
    if any(word in lowered for word in ["seepage", "leak", "damp", "moisture"]):
        actions.append("Inspect the waterproofing and sealant condition in the affected area.")
        actions.append("Repair active leak paths and dry the area before finishing repairs.")
    if any(word in lowered for word in ["thermal", "temperature", "hotspot"]):
        actions.append("Validate the thermal anomaly onsite and compare it with visible material conditions.")
    if "crack" in lowered:
        actions.append("Measure and monitor the crack width before selecting a repair method.")
    return actions or ["Conduct a targeted site inspection for a more precise diagnosis."]


def _find_missing_items(evidence: Dict[str, List[str]]) -> List[str]:
    missing: List[str] = []
    if not evidence["inspection"]:
        missing.append("Inspection observation: Not Available")
    if not evidence["thermal"]:
        missing.append("Thermal finding: Not Available")
    return missing or ["Not Available"]


def _match_images(
    area: str,
    inspection_doc: DocumentExtraction,
    thermal_doc: DocumentExtraction,
) -> List[str]:
    area_lower = area.lower()
    matches: List[str] = []

    for document in (inspection_doc, thermal_doc):
        for image in document.images:
            page_index = max(image.page_number - 1, 0)
            page_text = document.pages[page_index].lower() if page_index < len(document.pages) else ""
            if area_lower != "general" and area_lower in page_text:
                matches.append(image.image_path)

    if matches:
        return matches

    return [image.image_path for image in (inspection_doc.images[:1] + thermal_doc.images[:1])]


def _report_from_dict(data: dict) -> DDRReport:
    observations = []
    for item in data.get("area_wise_observations", []):
        severity_data = item.get("severity", {})
        observations.append(
            AreaObservation(
                area=item.get("area", "Not Available"),
                observation=item.get("observation", "Not Available"),
                supporting_evidence=item.get("supporting_evidence", ["Not Available"]),
                thermal_findings=item.get("thermal_findings", ["Not Available"]),
                probable_root_cause=item.get("probable_root_cause", "Not Available"),
                severity=SeverityAssessment(
                    level=severity_data.get("level", "Not Available"),
                    reasoning=severity_data.get("reasoning", "Not Available"),
                ),
                recommended_actions=item.get("recommended_actions", ["Not Available"]),
                additional_notes=item.get("additional_notes", ["Not Available"]),
                missing_or_unclear_information=item.get(
                    "missing_or_unclear_information",
                    ["Not Available"],
                ),
                image_refs=item.get("image_refs", ["Image Not Available"]),
            )
        )

    return DDRReport(
        property_issue_summary=data.get("property_issue_summary", ["Not Available"]),
        area_wise_observations=observations,
        additional_notes=data.get("additional_notes", ["Not Available"]),
        missing_or_unclear_information=data.get(
            "missing_or_unclear_information",
            ["Not Available"],
        ),
    )
