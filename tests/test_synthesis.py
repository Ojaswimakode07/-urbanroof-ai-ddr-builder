from src.ddr_builder.models import DocumentExtraction
from src.ddr_builder.synthesis import build_report
from src.ddr_builder.config import Settings


def test_heuristic_builder_returns_not_available_when_thermal_missing():
    inspection = DocumentExtraction(
        document_type="inspection",
        file_path="inspection.pdf",
        full_text="Roof area shows dampness and water seepage near the parapet wall.",
        pages=["Roof area shows dampness and water seepage near the parapet wall."],
        images=[],
    )
    thermal = DocumentExtraction(
        document_type="thermal",
        file_path="thermal.pdf",
        full_text="Not Available",
        pages=[],
        images=[],
    )

    report = build_report(inspection, thermal, Settings(openai_api_key=""))

    assert report.area_wise_observations
    assert report.area_wise_observations[0].area == "Roof"
    assert "Thermal finding: Not Available" in report.area_wise_observations[0].missing_or_unclear_information
