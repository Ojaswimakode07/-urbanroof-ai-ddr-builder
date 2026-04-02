from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List


@dataclass
class ExtractedImage:
    source_document: str
    page_number: int
    image_path: str
    caption_hint: str = "Not Available"


@dataclass
class DocumentExtraction:
    document_type: str
    file_path: str
    full_text: str
    pages: List[str]
    images: List[ExtractedImage] = field(default_factory=list)


@dataclass
class SeverityAssessment:
    level: str
    reasoning: str


@dataclass
class AreaObservation:
    area: str
    observation: str
    supporting_evidence: List[str]
    thermal_findings: List[str]
    probable_root_cause: str
    severity: SeverityAssessment
    recommended_actions: List[str]
    additional_notes: List[str]
    missing_or_unclear_information: List[str]
    image_refs: List[str]


@dataclass
class DDRReport:
    property_issue_summary: List[str]
    area_wise_observations: List[AreaObservation]
    additional_notes: List[str]
    missing_or_unclear_information: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
