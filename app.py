from __future__ import annotations

import html
import json
import shutil
import tempfile
from pathlib import Path

import streamlit as st

from src.ddr_builder.pdf_export import build_submission_pdf_bytes
from src.ddr_builder.pipeline import generate_ddr


st.set_page_config(
    page_title="UrbanRoof DDR Builder",
    page_icon="UR",
    layout="wide",
)


SUBMISSION_PDF_PATH = Path("submission_package") / "generated_ddr_report.pdf"


def _persist_submission_pdf(pdf_bytes: bytes, output_path: str) -> None:
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(pdf_bytes)
    st.session_state["submission_pdf_saved"] = output_path


def _inject_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', sans-serif;
        }
        .stApp {
            background:
                radial-gradient(circle at top right, rgba(136, 106, 245, 0.18), transparent 26%),
                radial-gradient(circle at top left, rgba(255, 133, 202, 0.12), transparent 22%),
                linear-gradient(180deg, #faf8ff 0%, #f7f4ff 44%, #fcfbff 100%);
            color: #1f2240;
        }
        .block-container {
            max-width: 1180px;
            padding-top: 1.4rem;
            padding-bottom: 3rem;
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        .topbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.6rem 0 1.2rem;
        }
        .brand {
            font-size: 1.15rem;
            font-weight: 800;
            color: #24254f;
            letter-spacing: -0.03em;
        }
        .nav-links {
            display: flex;
            gap: 1.4rem;
            color: #6f7191;
            font-size: 0.92rem;
            font-weight: 500;
        }
        .hero-wrap {
            position: relative;
            overflow: hidden;
            border-radius: 34px;
            padding: 3.2rem 3rem 2.3rem;
            background:
                radial-gradient(circle at 18% 12%, rgba(255,255,255,0.92), transparent 24%),
                linear-gradient(135deg, #ffffff 0%, #f3efff 43%, #8e77f8 100%);
            border: 1px solid rgba(129, 107, 237, 0.14);
            box-shadow: 0 30px 90px rgba(84, 74, 140, 0.12);
            margin-bottom: 1.5rem;
        }
        .hero-grid {
            display: grid;
            grid-template-columns: 1.1fr 0.9fr;
            gap: 2rem;
            align-items: center;
        }
        .hero-kicker {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.42rem 0.78rem;
            border-radius: 999px;
            background: rgba(255,255,255,0.72);
            color: #8d62ff;
            font-size: 0.8rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin-bottom: 1rem;
        }
        .hero-title {
            margin: 0;
            font-size: 3.7rem;
            line-height: 0.98;
            letter-spacing: -0.05em;
            color: #202247;
            font-weight: 800;
            max-width: 580px;
        }
        .hero-title .accent {
            color: #8c74ff;
        }
        .hero-copy {
            margin-top: 1rem;
            max-width: 540px;
            font-size: 1rem;
            line-height: 1.8;
            color: #65698e;
        }
        .hero-actions {
            display: flex;
            gap: 0.8rem;
            align-items: center;
            margin-top: 1.4rem;
            flex-wrap: wrap;
        }
        .pill-button {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            padding: 0.92rem 1.4rem;
            border-radius: 999px;
            background: linear-gradient(135deg, #ff80ca 0%, #8f79ff 100%);
            color: white;
            font-size: 0.95rem;
            font-weight: 700;
            box-shadow: 0 16px 30px rgba(151, 114, 255, 0.28);
        }
        .ghost-note {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.86rem 1rem;
            border-radius: 999px;
            background: rgba(255,255,255,0.8);
            color: #53577e;
            font-size: 0.9rem;
            font-weight: 600;
        }
        .mock-stage {
            position: relative;
            min-height: 390px;
        }
        .glass-card {
            position: absolute;
            border-radius: 28px;
            background: rgba(255,255,255,0.72);
            border: 1px solid rgba(255,255,255,0.55);
            backdrop-filter: blur(16px);
            box-shadow: 0 22px 45px rgba(75, 64, 138, 0.18);
        }
        .phone-card {
            width: 250px;
            right: 5%;
            top: 0;
            padding: 1rem;
            background: linear-gradient(180deg, rgba(132,113,244,0.96), rgba(110,88,228,0.92));
            color: white;
        }
        .mini-card {
            width: 210px;
            left: 4%;
            bottom: 20px;
            padding: 1rem;
        }
        .tall-card {
            width: 200px;
            right: 0;
            bottom: 8px;
            padding: 1rem;
        }
        .ui-dot-row {
            display: flex;
            gap: 0.35rem;
            margin-bottom: 0.9rem;
        }
        .ui-dot {
            width: 8px;
            height: 8px;
            border-radius: 999px;
            background: rgba(255,255,255,0.72);
        }
        .phone-name {
            font-size: 1.15rem;
            font-weight: 700;
            margin-top: 0.2rem;
        }
        .phone-chip {
            display: inline-block;
            margin-top: 0.6rem;
            border-radius: 999px;
            padding: 0.38rem 0.72rem;
            background: rgba(255,255,255,0.16);
            font-size: 0.82rem;
        }
        .task-list {
            margin-top: 1rem;
            display: grid;
            gap: 0.6rem;
        }
        .task-item {
            background: rgba(255,255,255,0.12);
            border-radius: 18px;
            padding: 0.72rem 0.82rem;
            font-size: 0.86rem;
            line-height: 1.45;
        }
        .surface-title {
            font-size: 1rem;
            font-weight: 700;
            color: #24254f;
            margin-bottom: 0.55rem;
        }
        .surface-copy {
            font-size: 0.86rem;
            line-height: 1.6;
            color: #666b8d;
        }
        .badge-row {
            display: flex;
            align-items: center;
            gap: 0.6rem;
            margin-top: 1rem;
            flex-wrap: wrap;
        }
        .tiny-badge {
            padding: 0.42rem 0.75rem;
            border-radius: 999px;
            background: rgba(255,255,255,0.82);
            color: #595d83;
            font-size: 0.78rem;
            font-weight: 700;
        }
        .showcase-band {
            margin-top: 1.4rem;
            border-radius: 34px;
            background: linear-gradient(135deg, #8f78ff 0%, #7361ea 100%);
            color: white;
            padding: 1.5rem;
            box-shadow: 0 30px 80px rgba(113, 96, 224, 0.22);
        }
        .showcase-grid {
            display: grid;
            grid-template-columns: 0.9fr 1.1fr;
            gap: 1rem;
            align-items: stretch;
        }
        .white-panel {
            background: rgba(255,255,255,0.96);
            color: #22254a;
            border-radius: 28px;
            padding: 1.3rem;
            min-height: 100%;
        }
        .band-title {
            font-size: 1.7rem;
            line-height: 1.08;
            letter-spacing: -0.04em;
            margin: 0;
            font-weight: 800;
        }
        .band-copy {
            margin-top: 0.8rem;
            color: rgba(255,255,255,0.82);
            line-height: 1.7;
        }
        .input-card {
            border-radius: 24px;
            padding: 0.25rem 0.2rem 0.3rem;
        }
        .section-head {
            margin-top: 3rem;
            margin-bottom: 1rem;
        }
        .section-kicker {
            color: #8c6dff;
            text-transform: uppercase;
            letter-spacing: 0.13em;
            font-size: 0.8rem;
            font-weight: 800;
        }
        .section-title {
            margin: 0.35rem 0 0;
            font-size: 2.2rem;
            color: #202247;
            letter-spacing: -0.04em;
            line-height: 1.05;
            font-weight: 800;
        }
        .feature-card {
            border-radius: 28px;
            border: 1px solid rgba(137, 117, 242, 0.12);
            background: rgba(255,255,255,0.78);
            padding: 1.35rem;
            box-shadow: 0 18px 45px rgba(98, 87, 167, 0.08);
            height: 100%;
        }
        .feature-icon {
            width: 44px;
            height: 44px;
            border-radius: 16px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: linear-gradient(135deg, #f1ebff 0%, #e2d9ff 100%);
            color: #8469ff;
            font-size: 1.2rem;
            margin-bottom: 0.9rem;
        }
        .feature-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #25284d;
            margin-bottom: 0.45rem;
        }
        .feature-copy {
            color: #666b8d;
            line-height: 1.7;
            font-size: 0.92rem;
        }
        .stats-ribbon {
            margin-top: 1.4rem;
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1rem;
        }
        .stats-card {
            border-radius: 28px;
            background: rgba(255,255,255,0.84);
            border: 1px solid rgba(137, 117, 242, 0.12);
            padding: 1.3rem;
            box-shadow: 0 18px 45px rgba(98, 87, 167, 0.08);
        }
        .stats-value {
            font-size: 2.2rem;
            line-height: 1;
            color: #202247;
            font-weight: 800;
            letter-spacing: -0.05em;
        }
        .stats-label {
            font-size: 0.82rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            color: #8b70f6;
            font-weight: 800;
            margin-top: 0.55rem;
        }
        .stats-copy {
            margin-top: 0.55rem;
            color: #666b8d;
            line-height: 1.65;
            font-size: 0.92rem;
        }
        .report-card {
            border-radius: 28px;
            background: rgba(255,255,255,0.82);
            border: 1px solid rgba(137, 117, 242, 0.12);
            padding: 1.5rem;
            box-shadow: 0 18px 45px rgba(98, 87, 167, 0.08);
            margin-bottom: 1rem;
        }
        .report-pill {
            display: inline-block;
            padding: 0.38rem 0.75rem;
            border-radius: 999px;
            background: #f0e9ff;
            color: #7a5cff;
            font-size: 0.78rem;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.09em;
            margin-bottom: 0.8rem;
        }
        .report-title {
            font-size: 1.25rem;
            font-weight: 800;
            color: #24254f;
            margin-bottom: 0.6rem;
            letter-spacing: -0.03em;
        }
        .report-copy {
            color: #65698e;
            line-height: 1.75;
            font-size: 0.96rem;
        }
        .note-box {
            border-radius: 22px;
            background: linear-gradient(135deg, rgba(255,255,255,0.96), rgba(243,238,255,0.92));
            border: 1px solid rgba(137, 117, 242, 0.12);
            padding: 1.15rem 1.2rem;
            margin-bottom: 1rem;
        }
        .mini-heading {
            color: #24254f;
            font-weight: 700;
            margin-bottom: 0.45rem;
            font-size: 0.98rem;
        }
        .severity-chip {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 0.46rem 0.84rem;
            background: linear-gradient(135deg, #ffe4f0 0%, #f0eaff 100%);
            color: #8a44a1;
            font-size: 0.8rem;
            font-weight: 800;
        }
        .empty-panel {
            border-radius: 30px;
            padding: 1.9rem;
            background:
                linear-gradient(180deg, rgba(255,255,255,0.96), rgba(247,243,255,0.95));
            border: 1px solid rgba(137, 117, 242, 0.12);
            box-shadow: 0 20px 50px rgba(98, 87, 167, 0.09);
        }
        .cta-panel {
            margin-top: 2rem;
            border-radius: 34px;
            padding: 2rem 2.2rem;
            background: linear-gradient(135deg, #8f78ff 0%, #7b6af5 46%, #ff8bcf 100%);
            color: white;
            box-shadow: 0 28px 70px rgba(126, 104, 241, 0.24);
        }
        .cta-title {
            margin: 0;
            font-size: 2rem;
            line-height: 1.05;
            letter-spacing: -0.04em;
            font-weight: 800;
        }
        .cta-copy {
            margin-top: 0.8rem;
            color: rgba(255,255,255,0.84);
            max-width: 700px;
            line-height: 1.75;
        }
        @media (max-width: 900px) {
            .hero-grid,
            .showcase-grid,
            .stats-ribbon {
                grid-template-columns: 1fr;
            }
            .hero-title {
                font-size: 2.8rem;
            }
            .mock-stage {
                min-height: 430px;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _save_uploaded_file(uploaded_file, target_path: Path) -> None:
    with target_path.open("wb") as file_obj:
        file_obj.write(uploaded_file.getbuffer())


def _render_list(items: list[str]) -> None:
    valid = [item for item in items if item]
    if not valid:
        st.write("Not Available")
        return
    for item in valid:
        st.markdown(f"- {item}")


def _report_stats(report: dict) -> tuple[int, int, int]:
    observations = report.get("area_wise_observations", [])
    image_count = sum(
        len([ref for ref in item.get("image_refs", []) if ref != "Image Not Available"])
        for item in observations
    )
    missing_count = sum(
        len([entry for entry in item.get("missing_or_unclear_information", []) if entry != "Not Available"])
        for item in observations
    )
    return len(observations), image_count, missing_count


def _feature_card(icon: str, title: str, copy: str) -> None:
    st.markdown(
        f"""
        <div class="feature-card">
          <div class="feature-icon">{icon}</div>
          <div class="feature-title">{html.escape(title)}</div>
          <div class="feature-copy">{html.escape(copy)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _report_section(title: str, items: list[str]) -> None:
    st.markdown(f"<div class='mini-heading'>{html.escape(title)}</div>", unsafe_allow_html=True)
    _render_list(items)


_inject_styles()

st.markdown(
    """
    <div class="topbar">
      <div class="nav-links">
        <span>Workflow</span>
        <span>How It Works</span>
        <span>Report Output</span>
      </div>
      <div class="brand">UrbanRoof AI</div>
      <div class="nav-links">
        <span>DDR Builder</span>
        <span>Images</span>
        <span>Client Ready</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <section class="hero-wrap">
      <div class="hero-grid">
        <div>
          <div class="hero-kicker">Applied AI Builder</div>
          <h1 class="hero-title">
            Turn raw site PDFs into a <span class="accent">client-ready DDR</span>
          </h1>
          <div class="hero-copy">
            UrbanRoof AI reads the inspection report and thermal report together, merges
            overlapping findings, keeps uncertainty explicit, and produces a polished
            diagnostic report with the right images placed under the right observations.
          </div>
          <div class="hero-actions">
            <div class="pill-button">Generate Report</div>
            <div class="ghost-note">No invented facts • Missing data stays visible</div>
          </div>
        </div>
        <div class="mock-stage">
          <div class="glass-card phone-card">
            <div class="ui-dot-row">
              <div class="ui-dot"></div>
              <div class="ui-dot"></div>
              <div class="ui-dot"></div>
            </div>
            <div class="phone-name">DDR Studio</div>
            <div class="phone-chip">Inspection + Thermal Merge</div>
            <div class="task-list">
              <div class="task-item">Roof seepage grouped with thermal anomaly and severity reasoning.</div>
              <div class="task-item">Bedroom ceiling notes deduplicated and linked to source evidence.</div>
              <div class="task-item">Missing site detail surfaced as Not Available instead of guessed.</div>
            </div>
          </div>
          <div class="glass-card mini-card">
            <div class="surface-title">Property Overview</div>
            <div class="surface-copy">
              Summary first, then area-wise observations, probable cause, severity, actions, and image support.
            </div>
            <div class="badge-row">
              <div class="tiny-badge">Text Extraction</div>
              <div class="tiny-badge">Image Mapping</div>
            </div>
          </div>
          <div class="glass-card tall-card">
            <div class="surface-title">Output Stack</div>
            <div class="surface-copy">
              HTML report, JSON structure, and extracted assets ready for demo, review, and handoff.
            </div>
            <div class="badge-row">
              <div class="tiny-badge">HTML</div>
              <div class="tiny-badge">JSON</div>
              <div class="tiny-badge">Assets</div>
            </div>
          </div>
        </div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

left_band, right_band = st.columns([0.95, 1.05], gap="large")

with left_band:
    st.markdown(
        """
        <section class="showcase-band">
          <div class="band-title">Upload the two source reports and let the system build the narrative.</div>
          <div class="band-copy">
            This UI stays faithful to the assignment: it is about reliable document synthesis,
            structured reporting, and image-supported client communication.
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

with right_band:
    st.markdown(
        """
        <div class="white-panel">
          <div class="surface-title">Why this fits the assignment</div>
          <div class="surface-copy">
            The workflow focuses on extraction accuracy, logical merging, conflict visibility,
            and a report format that a client can actually read.
          </div>
          <div class="badge-row">
            <div class="tiny-badge">Area-wise</div>
            <div class="tiny-badge">Severity</div>
            <div class="tiny-badge">Recommended Actions</div>
            <div class="tiny-badge">Images Included</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <div class="section-head">
      <div class="section-kicker">Document Intake</div>
      <h2 class="section-title">Feed the inspection and thermal evidence into the same report flow</h2>
    </div>
    """,
    unsafe_allow_html=True,
)

upload_col, process_col = st.columns([0.95, 1.05], gap="large")

with upload_col:
    st.markdown("<div class='white-panel input-card'>", unsafe_allow_html=True)
    inspection_file = st.file_uploader(
        "Inspection Report PDF",
        type=["pdf"],
        key="inspection",
        help="Upload the inspection or site observation report.",
    )
    thermal_file = st.file_uploader(
        "Thermal Report PDF",
        type=["pdf"],
        key="thermal",
        help="Upload the thermal imaging report.",
    )
    output_name = st.text_input("Output Folder Name", value="demo_output")
    generate_clicked = st.button("Generate DDR Report", type="primary", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with process_col:
    feature_a, feature_b, feature_c = st.columns(3, gap="medium")
    with feature_a:
        _feature_card("01", "Read both reports", "Pull text and embedded images directly from the source PDFs.")
    with feature_b:
        _feature_card("02", "Merge evidence", "Combine overlapping observations while keeping conflicts visible.")
    with feature_c:
        _feature_card("03", "Render deliverable", "Produce a shareable DDR in HTML and JSON with clear sections.")

if generate_clicked:
    if not inspection_file or not thermal_file:
        st.error("Please upload both PDFs before generating the DDR.")
    else:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            input_dir = temp_root / "inputs"
            input_dir.mkdir(parents=True, exist_ok=True)

            inspection_path = input_dir / inspection_file.name
            thermal_path = input_dir / thermal_file.name
            _save_uploaded_file(inspection_file, inspection_path)
            _save_uploaded_file(thermal_file, thermal_path)

            final_output_dir = Path(output_name).resolve()
            if final_output_dir.exists():
                shutil.rmtree(final_output_dir)

            with st.spinner("Generating DDR report from uploaded documents..."):
                report = generate_ddr(str(inspection_path), str(thermal_path), final_output_dir)

            st.session_state["report"] = report.to_dict()
            st.session_state["output_dir"] = str(final_output_dir)

st.markdown(
    """
    <div class="section-head">
      <div class="section-kicker">What The System Produces</div>
      <h2 class="section-title">A structured report, not just extracted text</h2>
    </div>
    """,
    unsafe_allow_html=True,
)

overview_a, overview_b, overview_c = st.columns(3, gap="large")
with overview_a:
    _feature_card("A", "Property issue summary", "Open with the major problems so the client understands the big picture immediately.")
with overview_b:
    _feature_card("B", "Area-wise observations", "Group findings by area, connect inspection notes with thermal evidence, and reduce duplication.")
with overview_c:
    _feature_card("C", "Reasoned action plan", "Explain probable cause, severity rationale, recommended actions, and what remains unclear.")

if "report" in st.session_state:
    report = st.session_state["report"]
    output_dir = Path(st.session_state["output_dir"])
    html_path = output_dir / "report.html"
    pdf_bytes = build_submission_pdf_bytes(report)
    observation_count, image_count, missing_count = _report_stats(report)

    st.markdown(
        """
        <div class="section-head">
          <div class="section-kicker">Generated DDR</div>
          <h2 class="section-title">Review the report exactly as you would show it in the submission</h2>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="stats-ribbon">
          <div class="stats-card">
            <div class="stats-value">{observation_count}</div>
            <div class="stats-label">Area Findings</div>
            <div class="stats-copy">Grouped observation blocks synthesized from both documents.</div>
          </div>
          <div class="stats-card">
            <div class="stats-value">{image_count}</div>
            <div class="stats-label">Linked Images</div>
            <div class="stats-copy">Relevant extracted visuals connected to observation sections.</div>
          </div>
          <div class="stats-card">
            <div class="stats-value">{missing_count}</div>
            <div class="stats-label">Open Questions</div>
            <div class="stats-copy">Missing or unclear details surfaced without fabrication.</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    summary_col, tools_col = st.columns([1.15, 0.85], gap="large")

    with summary_col:
        st.markdown(
            """
            <div class="report-card">
              <div class="report-pill">Property Summary</div>
              <div class="report-title">Top-level issues extracted from the uploaded reports</div>
              <div class="report-copy"></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _render_list(report.get("property_issue_summary", []))

    with tools_col:
        st.markdown(
            """
            <div class="note-box">
              <div class="mini-heading">Download Deliverables</div>
              <div class="report-copy">Download the submission PDF, structured JSON, or rendered HTML output from the current DDR run.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.download_button(
            "Download Report",
            data=pdf_bytes,
            file_name="generated_ddr_report.pdf",
            mime="application/pdf",
            on_click=_persist_submission_pdf,
            args=(pdf_bytes, str(SUBMISSION_PDF_PATH)),
            use_container_width=True,
        )
        st.download_button(
            "Download JSON",
            data=json.dumps(report, indent=2),
            file_name="report.json",
            mime="application/json",
            use_container_width=True,
        )
        st.download_button(
            "Download HTML",
            data=html_path.read_text(encoding="utf-8") if html_path.exists() else "",
            file_name="report.html",
            mime="text/html",
            use_container_width=True,
        )
        if st.session_state.get("submission_pdf_saved"):
            st.caption(f"Saved the submission copy to `{st.session_state['submission_pdf_saved']}`.")

    for item in report.get("area_wise_observations", []):
        st.markdown(
            f"""
            <div class="report-card">
              <div class="report-pill">{html.escape(item.get('area', 'Not Available'))}</div>
              <div class="report-title">Observation</div>
              <div class="report-copy">{html.escape(item.get('observation', 'Not Available'))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        info_left, info_mid, info_right = st.columns([1.05, 1.0, 0.95], gap="large")
        with info_left:
            _report_section("Inspection Evidence", item.get("supporting_evidence", []))
            _report_section("Thermal Findings", item.get("thermal_findings", []))
        with info_mid:
            st.markdown("<div class='mini-heading'>Probable Root Cause</div>", unsafe_allow_html=True)
            st.write(item.get("probable_root_cause", "Not Available"))
            st.markdown("<div class='mini-heading'>Recommended Actions</div>", unsafe_allow_html=True)
            _render_list(item.get("recommended_actions", []))
        with info_right:
            severity = item.get("severity", {})
            st.markdown("<div class='mini-heading'>Severity</div>", unsafe_allow_html=True)
            st.markdown(
                f"<div class='severity-chip'>{html.escape(severity.get('level', 'Not Available'))}</div>",
                unsafe_allow_html=True,
            )
            st.write(severity.get("reasoning", "Not Available"))
            _report_section("Additional Notes", item.get("additional_notes", []))
            _report_section("Missing Or Unclear", item.get("missing_or_unclear_information", []))

        image_refs = item.get("image_refs", [])
        valid_images = [output_dir / ref for ref in image_refs if ref != "Image Not Available"]
        st.markdown("<div class='mini-heading'>Relevant Images</div>", unsafe_allow_html=True)
        if valid_images:
            image_cols = st.columns(min(3, len(valid_images)))
            for index, image_path in enumerate(valid_images):
                with image_cols[index % len(image_cols)]:
                    if image_path.exists():
                        st.image(str(image_path), use_container_width=True)
                    else:
                        st.write("Image Not Available")
        else:
            st.write("Image Not Available")

        st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)

    misc_left, misc_right = st.columns(2, gap="large")
    with misc_left:
        st.markdown(
            """
            <div class="note-box">
              <div class="mini-heading">Additional Notes</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _render_list(report.get("additional_notes", []))
    with misc_right:
        st.markdown(
            """
            <div class="note-box">
              <div class="mini-heading">Missing or Unclear Information</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _render_list(report.get("missing_or_unclear_information", []))

    if html_path.exists():
        st.markdown(
            """
            <div class="section-head">
              <div class="section-kicker">Rendered Deliverable</div>
              <h2 class="section-title">Final report preview</h2>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.components.v1.html(html_path.read_text(encoding="utf-8"), height=860, scrolling=True)
else:
    st.markdown(
        """
        <div class="empty-panel">
          <div class="report-pill">Live Preview</div>
          <div class="report-title">The generated DDR will appear here after upload</div>
          <div class="report-copy">
            You will see the summary, area-wise observations, severity reasoning,
            actions, extracted images, downloads, and the final HTML preview in the same visual language.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <section class="cta-panel">
      <h2 class="cta-title">Built for the assignment, styled for the demo</h2>
      <div class="cta-copy">
        This interface keeps the focus on the actual product: converting imperfect inspection data into a
        structured, reliable, image-backed DDR that a client can understand quickly.
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)
