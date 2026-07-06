from __future__ import annotations

import argparse
import json
from pathlib import Path

from fisioflow_agents import FisioFlowOrchestrator
from fisioflow_agents.tools import load_json, save_markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Run FisioFlow Agents demo")
    parser.add_argument("--sample", default="data/sample_cases.json", help="Path to sample cases JSON")
    parser.add_argument("--index", type=int, default=0, help="Sample case index")
    parser.add_argument("--out", default="outputs/report.md", help="Markdown output path")
    args = parser.parse_args()

    cases = load_json(args.sample)
    case = cases[args.index]
    orchestrator = FisioFlowOrchestrator()
    result = orchestrator.run(case)

    save_markdown(args.out, result["markdown_report"])
    print(result["markdown_report"])
    print(f"\nSaved markdown report to: {Path(args.out).resolve()}")


if __name__ == "__main__":
    main()
