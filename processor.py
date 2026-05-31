"""
Core document processing logic — text extraction and Claude AI analysis.
"""

import json
import re
from pathlib import Path
from datetime import datetime

import anthropic
import PyPDF2
from docx import Document


# ── Text extraction ──────────────────────────────────────────────────────────

def extract_text_pdf(path: Path) -> str:
    text_parts = []
    with open(path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
    return "\n".join(text_parts)


def extract_text_docx(path: Path) -> str:
    doc = Document(str(path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def extract_text_txt(path: Path) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Cannot decode {path.name} with any supported encoding")


def extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    extractors = {
        ".pdf": extract_text_pdf,
        ".docx": extract_text_docx,
        ".txt": extract_text_txt,
    }
    if ext not in extractors:
        raise ValueError(f"Unsupported file type: {ext}")
    text = extractors[ext](path)
    if not text.strip():
        raise ValueError(f"No text could be extracted from {path.name}")
    return text


# ── Claude analysis ──────────────────────────────────────────────────────────

ANALYSIS_PROMPT = """Analyze the following document and respond ONLY with a valid JSON object (no markdown, no explanation).

Required JSON structure:
{{
  "document_type": "invoice | contract | report | email | memo | legal | financial | other",
  "language": "English | Russian | Spanish | ...",
  "summary": "3-5 sentence executive summary",
  "key_information": {{
    "dates": ["list of important dates found"],
    "names": ["list of people or organizations"],
    "amounts": ["list of monetary amounts or quantities"],
    "deadlines": ["list of deadlines or due dates"]
  }},
  "action_items": ["list of action items or things requiring attention"],
  "important_points": ["list of the most important facts or statements"],
  "sentiment": "positive | neutral | negative | mixed",
  "confidence_score": 0.0
}}

Document text:
---
{text}
---"""


def analyze_with_claude(text: str, client: anthropic.Anthropic) -> dict:
    # Truncate very long documents to stay within token limits (~100k chars)
    truncated = text[:100_000]
    if len(text) > 100_000:
        truncated += "\n\n[Document truncated for analysis — original length exceeded limit]"

    try:
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=2048,
            messages=[
                {
                    "role": "user",
                    "content": ANALYSIS_PROMPT.format(text=truncated),
                }
            ],
        )
    except Exception as api_err:
        import traceback
        traceback.print_exc()
        raise ValueError(f"Claude API error [{type(api_err).__name__}]: {api_err}") from api_err

    raw = message.content[0].text.strip()

    # Strip markdown code fences (```json ... ``` or ``` ... ```)
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```\s*$", "", raw)
    raw = raw.strip()

    # Extract JSON object if there's surrounding text
    match = re.search(r"\{[\s\S]*\}", raw)
    if match:
        raw = match.group(0)

    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Claude returned invalid JSON: {e}\nRaw response:\n{raw}")


# ── Main processing pipeline ─────────────────────────────────────────────────

def process_document(path: Path, client: anthropic.Anthropic) -> dict:
    """Extract text from a document and run Claude analysis. Returns result dict."""
    text = extract_text(path)
    analysis = analyze_with_claude(text, client)

    return {
        "file": {
            "name": path.name,
            "path": str(path.resolve()),
            "size_bytes": path.stat().st_size,
            "extension": path.suffix.lower(),
        },
        "processed_at": datetime.now().isoformat(),
        "text_length": len(text),
        "analysis": analysis,
    }


# ── Export helpers ────────────────────────────────────────────────────────────

def save_json(result: dict, output_dir: Path) -> Path:
    stem = Path(result["file"]["name"]).stem
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = output_dir / f"{stem}_{timestamp}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def save_txt_report(result: dict, output_dir: Path) -> Path:
    stem = Path(result["file"]["name"]).stem
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = output_dir / f"{stem}_{timestamp}_report.txt"

    a = result["analysis"]
    lines = [
        "=" * 70,
        "  AI DOCUMENT ANALYSIS REPORT",
        "=" * 70,
        f"  File      : {result['file']['name']}",
        f"  Processed : {result['processed_at']}",
        f"  Characters: {result['text_length']:,}",
        "=" * 70,
        "",
        f"DOCUMENT TYPE : {a.get('document_type', 'N/A').upper()}",
        f"LANGUAGE      : {a.get('language', 'N/A')}",
        f"SENTIMENT     : {a.get('sentiment', 'N/A')}",
        f"CONFIDENCE    : {a.get('confidence_score', 0):.0%}",
        "",
        "─" * 70,
        "EXECUTIVE SUMMARY",
        "─" * 70,
        a.get("summary", ""),
        "",
        "─" * 70,
        "KEY INFORMATION",
        "─" * 70,
    ]

    ki = a.get("key_information", {})
    for section, items in ki.items():
        if items:
            lines.append(f"\n  {section.upper()}:")
            for item in items:
                lines.append(f"    • {item}")

    lines += [
        "",
        "─" * 70,
        "ACTION ITEMS",
        "─" * 70,
    ]
    for item in a.get("action_items", []):
        lines.append(f"  ▶ {item}")

    lines += [
        "",
        "─" * 70,
        "IMPORTANT POINTS",
        "─" * 70,
    ]
    for point in a.get("important_points", []):
        lines.append(f"  ★ {point}")

    lines += ["", "=" * 70]

    out.write_text("\n".join(lines), encoding="utf-8")
    return out
