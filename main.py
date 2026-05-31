"""
AI Document Processor — entry point.

Usage:
    python main.py                          # interactive mode
    python main.py path/to/file.pdf         # single file
    python main.py path/to/folder/          # batch mode
    python main.py --sample                 # run built-in sample test
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich.text import Text
from rich import box

from processor import process_document, save_json, save_txt_report

console = Console()

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
OUTPUT_DIR = Path(__file__).parent / "output"


# ── Banner ────────────────────────────────────────────────────────────────────

def print_banner():
    console.print(Panel(
        Text.assemble(
            ("  AI Document Processor\n", "bold cyan"),
            ("  Powered by Claude Sonnet | ", "dim"),
            ("v1.0.0", "bold white"),
        ),
        border_style="cyan",
        padding=(0, 2),
    ))


# ── Helpers ───────────────────────────────────────────────────────────────────

def collect_files(target: Path) -> list[Path]:
    """Return list of supported files from a path (file or directory)."""
    if target.is_file():
        if target.suffix.lower() not in SUPPORTED_EXTENSIONS:
            console.print(f"[red]✗[/red] Unsupported file type: {target.suffix}")
            return []
        return [target]

    if target.is_dir():
        files = [
            f for f in sorted(target.rglob("*"))
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
        ]
        if not files:
            console.print(f"[yellow]No supported files found in {target}[/yellow]")
        return files

    console.print(f"[red]Path does not exist:[/red] {target}")
    return []


def print_result_summary(result: dict, json_path: Path, txt_path: Path):
    a = result["analysis"]
    table = Table(box=box.ROUNDED, border_style="green", show_header=False, padding=(0, 1))
    table.add_column("Field", style="bold cyan", no_wrap=True)
    table.add_column("Value", style="white")

    table.add_row("Document type", a.get("document_type", "N/A").upper())
    table.add_row("Language", a.get("language", "N/A"))
    table.add_row("Sentiment", a.get("sentiment", "N/A"))
    table.add_row("Confidence", f"{a.get('confidence_score', 0):.0%}")
    table.add_row("Characters", f"{result['text_length']:,}")

    summary = a.get("summary", "")
    if len(summary) > 120:
        summary = summary[:117] + "..."
    table.add_row("Summary", summary)

    action_items = a.get("action_items", [])
    if action_items:
        table.add_row("Action items", str(len(action_items)) + " found")

    console.print(table)
    console.print(f"  [dim]JSON →[/dim] {json_path}")
    console.print(f"  [dim]TXT  →[/dim] {txt_path}")


# ── Sample document test ──────────────────────────────────────────────────────

SAMPLE_TEXT = """INVOICE #INV-2024-0892
Date: November 15, 2024
Due Date: December 15, 2024

BILL TO:
Acme Corporation
123 Business Ave, New York, NY 10001
Contact: John Smith (john.smith@acme.com)

FROM:
TechSolutions Ltd
456 Innovation Drive, San Francisco, CA 94102

SERVICES RENDERED:
- Software development consulting (40 hrs @ $150/hr): $6,000.00
- Cloud infrastructure setup and migration: $2,500.00
- Technical documentation: $800.00

SUBTOTAL: $9,300.00
TAX (8.5%): $790.50
TOTAL DUE: $10,090.50

Payment Terms: Net 30. Late payments subject to 1.5% monthly interest.
Please reference invoice number INV-2024-0892 in your payment.
Wire transfer details provided upon request.

Thank you for your business!
"""


def run_sample(client: anthropic.Anthropic):
    console.print("\n[bold yellow]Running sample document test...[/bold yellow]")

    sample_path = OUTPUT_DIR / "sample_invoice.txt"
    OUTPUT_DIR.mkdir(exist_ok=True)
    sample_path.write_text(SAMPLE_TEXT, encoding="utf-8")
    console.print(f"  Created sample: {sample_path}\n")

    process_and_display([sample_path], client)


# ── Core processing loop ──────────────────────────────────────────────────────

def process_and_display(files: list[Path], client: anthropic.Anthropic):
    OUTPUT_DIR.mkdir(exist_ok=True)
    success, failed = 0, 0
    batch_results = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Processing documents...", total=len(files))

        for path in files:
            progress.update(task, description=f"[cyan]{path.name}[/cyan]")
            try:
                result = process_document(path, client)
                json_path = save_json(result, OUTPUT_DIR)
                txt_path = save_txt_report(result, OUTPUT_DIR)

                console.print(f"\n[bold green]✓ {path.name}[/bold green]")
                print_result_summary(result, json_path, txt_path)

                batch_results.append(result)
                success += 1
            except Exception as e:
                console.print(f"\n[bold red]✗ {path.name}[/bold red]")
                console.print(f"  [red]{e}[/red]")
                failed += 1
            finally:
                progress.advance(task)

    # Batch summary
    if len(files) > 1:
        console.print(Panel(
            f"[bold]Processed:[/bold] {success} succeeded, {failed} failed\n"
            f"[bold]Output folder:[/bold] {OUTPUT_DIR.resolve()}",
            title="Batch Summary",
            border_style="cyan",
        ))

    # Save combined batch JSON
    if len(batch_results) > 1:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        batch_path = OUTPUT_DIR / f"batch_{ts}.json"
        batch_path.write_text(
            json.dumps(batch_results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        console.print(f"[dim]Batch JSON → {batch_path}[/dim]")


# ── Interactive mode ──────────────────────────────────────────────────────────

def interactive_mode(client: anthropic.Anthropic):
    console.print("\n[bold]Enter a file or folder path (or [cyan]q[/cyan] to quit):[/bold]")
    while True:
        try:
            raw = input("  Path: ").strip().strip('"').strip("'")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        if raw.lower() in ("q", "quit", "exit"):
            console.print("[dim]Goodbye.[/dim]")
            break

        if not raw:
            continue

        files = collect_files(Path(raw))
        if files:
            process_and_display(files, client)

        console.print("\n[bold]Enter another path (or [cyan]q[/cyan] to quit):[/bold]")


# ── CLI entry point ───────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="AI-powered document processor using Claude",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("path", nargs="?", help="File or folder to process")
    parser.add_argument("--sample", action="store_true", help="Run built-in sample test")
    args = parser.parse_args()

    print_banner()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        console.print(Panel(
            "[red]ANTHROPIC_API_KEY environment variable is not set.[/red]\n\n"
            "Set it with:\n"
            "  [cyan]export ANTHROPIC_API_KEY=sk-ant-...[/cyan]  (Linux/macOS)\n"
            "  [cyan]$env:ANTHROPIC_API_KEY='sk-ant-...'[/cyan]  (PowerShell)",
            title="Missing API Key",
            border_style="red",
        ))
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    if args.sample:
        run_sample(client)
    elif args.path:
        files = collect_files(Path(args.path))
        if files:
            process_and_display(files, client)
    else:
        interactive_mode(client)


if __name__ == "__main__":
    main()
