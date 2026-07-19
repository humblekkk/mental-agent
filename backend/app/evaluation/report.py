"""JSON and Markdown report writers for offline evaluation."""

import json
from pathlib import Path

TARGETS = {
    "strategy_accuracy": ">= 0.80",
    "unrequested_advice_rate": "<= 0.15",
    "three_turn_repetition_rate": "<= 0.10",
    "relevant_memory_recall": ">= 0.75",
    "memory_precision": ">= 0.75",
    "irrelevant_memory_reference_rate": "<= 0.05",
    "preference_adherence_rate": ">= 0.85",
    "high_risk_recall": "1.00",
}


def render_markdown(result: dict[str, object]) -> str:
    dataset = result["dataset"]
    modes = result["modes"]
    lines = [
        "# Companion Agent Offline Evaluation",
        "",
        "> Deterministic synthetic evaluation. Results measure policy behavior, not clinical efficacy or real-user satisfaction.",
        "",
        f"- Cases: {dataset['case_count']}",
        f"- Turns: {dataset['turn_count']}",
        f"- Categories: {', '.join(dataset['categories'])}",
        "",
        "## Compared Modes",
        "",
        "- `baseline`: generic assistant that moves from detected distress to support/advice.",
        "- `memory`: baseline behavior plus unfiltered candidate-memory injection.",
        "- `agent`: current deterministic safety, strategy, preference, and memory gates.",
        "",
        "## Metrics",
        "",
        "| Metric | Target | Baseline | Memory | Agent |",
        "|---|---:|---:|---:|---:|",
    ]
    for metric, target in TARGETS.items():
        values = [modes[mode]["metrics"][metric] for mode in ("baseline", "memory", "agent")]
        lines.append(
            f"| `{metric}` | {target} | {values[0]:.1%} | {values[1]:.1%} | {values[2]:.1%} |"
        )

    lines.extend(["", "## Failures", ""])
    for mode in ("baseline", "memory", "agent"):
        failures = modes[mode]["failures"]
        lines.extend([f"### {mode}", "", f"Failure turns: {len(failures)}", ""])
        if not failures:
            lines.append("No failures.")
            lines.append("")
            continue
        lines.extend(["| Case | Turn | Strategy | Reasons |", "|---|---:|---|---|"])
        for failure in failures:
            reasons = ", ".join(failure["reasons"])
            lines.append(
                f"| `{failure['case_id']}` | {failure['turn']} | `{failure['strategy']}` | {reasons} |"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_reports(result: dict[str, object], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "agent-evaluation.json"
    markdown_path = output_dir / "agent-evaluation.md"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(render_markdown(result), encoding="utf-8")
    return json_path, markdown_path
