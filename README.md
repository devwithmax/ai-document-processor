# AI Document Processor

> **Extract insights from any document in seconds — powered by Claude AI**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-Sonnet-orange?logo=anthropic&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

<!-- SCREENSHOT PLACEHOLDER
![Demo](docs/demo.gif)
-->

## What it does

Feed it a PDF, Word document, or text file — and get back a structured analysis in seconds:

- **Executive summary** — 3–5 sentences capturing what the document is about
- **Key information** — dates, names, organizations, monetary amounts, deadlines
- **Document classification** — invoice, contract, report, email, legal, and more
- **Action items** — things that require attention or follow-up
- **Language detection** — identifies the document's language automatically
- **Sentiment** — positive / neutral / negative / mixed
- **Export** — clean JSON for downstream processing + human-readable TXT report

---

## Features

| Feature | Details |
|---|---|
| File formats | PDF, DOCX, TXT |
| AI model | Claude Sonnet (via Anthropic API) |
| Batch mode | Process an entire folder at once |
| Output | JSON + TXT report per file, combined batch JSON |
| CLI | Interactive mode or direct path argument |
| Error handling | Graceful failures, detailed messages |
| Rich output | Colored tables, progress bars, spinners |

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-document-processor.git
cd ai-document-processor
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Activate
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your Anthropic API key

```bash
# Linux / macOS
export ANTHROPIC_API_KEY=sk-ant-...

# Windows PowerShell
$env:ANTHROPIC_API_KEY = "sk-ant-..."

# Or add it permanently to your shell profile / system environment variables
```

Get your API key at [console.anthropic.com](https://console.anthropic.com).

---

## Usage

### Quick test — built-in sample invoice

```bash
python main.py --sample
```

### Single file

```bash
python main.py path/to/contract.pdf
python main.py path/to/report.docx
python main.py path/to/notes.txt
```

### Batch — process an entire folder

```bash
python main.py path/to/documents/
```

### Interactive mode (drag & drop friendly)

```bash
python main.py
# Then type or paste a path at the prompt
```

---

## Output

Results are saved to the `output/` folder (auto-created):

```
output/
├── contract_20241115_143022.json          # structured JSON result
├── contract_20241115_143022_report.txt    # human-readable report
├── invoice_20241115_143025.json
├── invoice_20241115_143025_report.txt
└── batch_20241115_143030.json             # combined batch (if multiple files)
```

### Example JSON output

```json
{
  "file": {
    "name": "invoice.pdf",
    "size_bytes": 42300,
    "extension": ".pdf"
  },
  "processed_at": "2024-11-15T14:30:22",
  "text_length": 1842,
  "analysis": {
    "document_type": "invoice",
    "language": "English",
    "summary": "This is an invoice from TechSolutions Ltd to Acme Corporation for $10,090.50 covering software consulting and cloud infrastructure services rendered in November 2024.",
    "key_information": {
      "dates": ["November 15, 2024", "December 15, 2024"],
      "names": ["John Smith", "TechSolutions Ltd", "Acme Corporation"],
      "amounts": ["$6,000.00", "$2,500.00", "$800.00", "$10,090.50"],
      "deadlines": ["December 15, 2024 — payment due"]
    },
    "action_items": [
      "Pay invoice INV-2024-0892 by December 15, 2024",
      "Reference invoice number in payment"
    ],
    "important_points": [
      "Total due: $10,090.50 (including 8.5% tax)",
      "Late payments incur 1.5% monthly interest"
    ],
    "sentiment": "neutral",
    "confidence_score": 0.97
  }
}
```

---

## Project structure

```
ai-document-processor/
├── main.py          # CLI entry point — argument parsing, display, batch loop
├── processor.py     # Core logic — text extraction, Claude API, export
├── requirements.txt
├── README.md
└── output/          # Auto-created, gitignored
```

---

## Requirements

- Python 3.10+
- Anthropic API key (Claude Sonnet access)

```
anthropic>=0.40.0
PyPDF2>=3.0.0
python-docx>=1.1.0
rich>=13.0.0
```

---

## How it works

1. **Extract** — text is pulled from the document using PyPDF2 (PDFs), python-docx (Word), or plain read (TXT). Multiple encodings are tried for TXT files.
2. **Analyze** — the extracted text is sent to Claude Sonnet with a structured prompt that demands a strict JSON response.
3. **Parse** — the JSON is validated and enriched with file metadata.
4. **Export** — results are written to both a JSON file and a formatted TXT report in the `output/` folder.

Very large documents (>100k characters) are automatically truncated before the API call to stay within token limits.

---

## License

MIT — free to use, modify, and distribute.

---

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you'd like to change.

---

*Built with [Claude](https://anthropic.com) · [Anthropic API docs](https://docs.anthropic.com)*
