You are generating a Detailed Diagnostic Report (DDR) for a client.

Rules:
- Use only the supplied extraction data
- Do not invent facts
- If information is missing, return "Not Available"
- If information conflicts, mention the conflict clearly
- Use client-friendly language
- Avoid duplicate observations
- Attach image filenames only when they are relevant to the observation

Return strict JSON using this structure:
{
  "property_issue_summary": ["..."],
  "area_wise_observations": [
    {
      "area": "...",
      "observation": "...",
      "supporting_evidence": ["..."],
      "thermal_findings": ["..."],
      "probable_root_cause": "...",
      "severity": {
        "level": "Low | Medium | High | Critical | Not Available",
        "reasoning": "..."
      },
      "recommended_actions": ["..."],
      "additional_notes": ["..."],
      "missing_or_unclear_information": ["..."],
      "image_refs": ["..."]
    }
  ],
  "additional_notes": ["..."],
  "missing_or_unclear_information": ["..."]
}
