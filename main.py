import argparse
import json
import logging
from pathlib import Path

from config import get_settings, setup_logging

logger = logging.getLogger(__name__)


def _print_summary(context: dict) -> None:
    scope = context.get("scope", {})
    completeness = context.get("completeness", {})
    spec = context.get("spec_analysis", {})
    rfis = context.get("rfis", {})

    trades = ", ".join(scope.get("trades_involved", []))
    sheet_count = len(scope.get("sheet_index", []))
    blockers = sum(1 for i in completeness.get("missing_documents", []) if i.get("severity") == "blocker")
    warnings = sum(1 for i in completeness.get("missing_documents", []) if i.get("severity") == "warning")

    print("\n=== Build Navigator - Document Analysis ===\n")
    print("[1/4] Scope Agent...")
    print(f"  Project: {scope.get('project_type', 'unknown')} - {scope.get('building_type', 'unknown')}")
    print(f"  Trades: {trades or 'none detected'}")
    print(f"  Sheets: {sheet_count} identified")

    print("\n[2/4] Completeness Agent...")
    print(f"  Status: {completeness.get('overall_completeness', 'unknown')}")
    print(f"  Issues: {blockers} blockers, {warnings} warnings")

    print("\n[3/4] Spec Analyst Agent...")
    print(f"  Cost drivers: {len(spec.get('cost_drivers', []))} found")
    print(f"  Easy misses: {len(spec.get('easy_misses', []))} found")

    print("\n[4/4] RFI Agent...")
    summary = rfis.get("summary", {})
    print(
        "  RFIs: "
        f"{summary.get('total_rfis', len(rfis.get('rfis', [])))} total "
        f"({summary.get('critical', 0)} critical, {summary.get('high', 0)} high, "
        f"{summary.get('medium', 0)} medium, {summary.get('low', 0)} low)"
    )
    print(f"  Readiness: {summary.get('estimate_readiness', 'unknown')}")

    print("\n=== Full Report ===\n")
    print(json.dumps(context, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Navigator Document Analysis Prototype")
    parser.add_argument("pdf_path", help="Path to plan set PDF")
    args = parser.parse_args()

    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    from pipeline import run_pipeline, save_output

    settings = get_settings()
    setup_logging(settings.log_level)

    logger.info("Processing: %s", pdf_path)
    result = run_pipeline(str(pdf_path), settings)
    _print_summary(result)
    output_path = save_output(result)
    print(f"\nReport saved to: {output_path}")


if __name__ == "__main__":
    main()
