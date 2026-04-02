# UrbanRoof AI DDR Builder

UrbanRoof AI DDR Builder is an applied AI workflow that turns technical site inspection PDFs into a structured DDR (Detailed Diagnostic Report), with a polished Streamlit frontend for demo and evaluation.

## Recommended Repository Name

`urbanroof-ai-ddr-builder`

## What It Does

- Extracts text from an inspection report and a thermal report
- Extracts relevant images from both PDFs
- Merges findings into a single structured DDR
- Flags missing or conflicting information instead of inventing facts
- Produces:
  - `report.html`
  - `report.json`
  - `submission_package/generated_ddr_report.pdf`
  - extracted image assets
- Includes a frontend where you can upload PDFs, generate the DDR, review the output, and download artifacts

## Project Structure

```text
.
├── requirements.txt
├── README.md
├── app.py
├── .env.example
├── prompts/
│   └── ddr_prompt.md
├── src/
│   └── ddr_builder/
│       ├── __init__.py
│       ├── cli.py
│       ├── config.py
│       ├── extractors.py
│       ├── models.py
│       ├── render.py
│       └── synthesis.py
├── templates/
│   └── report.html.j2
└── tests/
    └── test_synthesis.py
```

## Setup

```bash
pip install -r requirements.txt
```

Create `.env` if you want LLM-based synthesis:

```bash
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4.1-mini
```

If no API key is present, the app uses a deterministic heuristic fallback so the pipeline still works.

## Usage

### Frontend Demo

```bash
streamlit run app.py
```

This opens a UI where you can:

- Upload the inspection and thermal PDFs
- Generate the DDR from the browser
- Review the structured output and extracted images
- Download `generated_ddr_report.pdf`, `report.html`, and `report.json`

### CLI

If you want the script-only flow:

Place your files anywhere and run:

```bash
python -m src.ddr_builder.cli ^
  --inspection "path\\to\\Inspection Report.pdf" ^
  --thermal "path\\to\\Thermal Report.pdf" ^
  --output "output"
```

## Outputs

- `output/report.html`: client-friendly DDR with images placed under matching observations
- `output/report.json`: structured machine-readable DDR data
- `submission_package/generated_ddr_report.pdf`: submission-ready PDF saved when `Download Report` is clicked in the UI
- `output/assets/`: extracted source images

## How It Handles Edge Cases

- Missing fields are written as `Not Available`
- Conflicting observations are surfaced explicitly in `Missing or Unclear Information`
- Duplicate observations are merged using normalized area + issue matching
- If an expected image is unavailable, the rendered report shows `Image Not Available`

## What To Show In Your Submission

- Streamlit frontend walkthrough
- Short Loom demo of the pipeline
- Generated `report.html`
- `report.json`
- Screenshots of the generated report if needed
- GitHub repository link

## Notes

- The extraction logic is reusable for similar inspection-style PDFs
- Image-to-observation mapping is heuristic by page proximity unless improved with richer metadata
- For the best demo experience, use `streamlit run app.py`
