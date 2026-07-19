"""CLI: python -m app.evaluation.run --output evaluation-results"""

import argparse
from pathlib import Path

from app.evaluation.evaluator import evaluate_all
from app.evaluation.report import write_reports


def main() -> None:
    parser = argparse.ArgumentParser(description="Run deterministic companion Agent evaluation")
    parser.add_argument("--output", type=Path, default=Path("evaluation-results"))
    args = parser.parse_args()
    result = evaluate_all()
    json_path, markdown_path = write_reports(result, args.output)
    agent_metrics = result["modes"]["agent"]["metrics"]
    print(f"Evaluated {result['dataset']['case_count']} cases / {result['dataset']['turn_count']} turns")
    print(f"Agent strategy accuracy: {agent_metrics['strategy_accuracy']:.1%}")
    print(f"JSON: {json_path}")
    print(f"Markdown: {markdown_path}")


if __name__ == "__main__":
    main()
