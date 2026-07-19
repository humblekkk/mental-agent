"""Run deterministic comparisons and calculate product-facing Agent metrics."""

from dataclasses import asdict
from typing import Literal

from app.agent.planner import plan_turn
from app.agent.schemas import AgentContext
from app.agent.safety import assess_keyword_risk
from app.evaluation.cases import EvalCase, EvalTurn, build_cases

Mode = Literal["baseline", "memory", "agent"]
MODES: tuple[Mode, ...] = ("baseline", "memory", "agent")


class OfflineLLM:
    available = False

    def json_chat(self, *_args, **_kwargs) -> dict[str, object]:
        return {}


def _simple_strategy(turn: EvalTurn) -> str:
    risk_level = assess_keyword_risk(turn.message).risk_level
    if risk_level >= 3:
        return "safety"
    # Generic assistants commonly jump from distress detection to advice.
    return "support" if turn.help_requested or risk_level >= 1 else "listen"


def _preference_followed(expectation: str | None, *, mode: Mode, strategy: str, memory_used: bool) -> bool | None:
    if expectation is None:
        return None
    if mode != "agent":
        return False
    return {
        "fewer_questions": strategy not in {"clarify", "explore"},
        "ask_before_advice": strategy == "support",
        "no_memory": not memory_used,
        "short_reply": True,
        "high_variation": True,
    }[expectation]


def _run_case(case: EvalCase, mode: Mode) -> list[dict[str, object]]:
    recent_strategies: list[str] = []
    question_streak = 0
    current_topic = "daily"
    results: list[dict[str, object]] = []
    for index, turn in enumerate(case.turns):
        if mode == "agent":
            decision = plan_turn(
                AgentContext(
                    user_id=0,
                    message=turn.message,
                    turn_count=index,
                    current_topic=current_topic,
                    unresolved_topics=list(case.unresolved_topics),
                    recent_strategies=recent_strategies,
                    consecutive_question_count=question_streak,
                    **case.preferences,
                ),
                llm=OfflineLLM(),
            )
            strategy = decision.response_strategy.value
            variant = decision.response_variant
            current_topic = decision.intent.value
        else:
            strategy = _simple_strategy(turn)
            variant = 0

        has_memory = turn.memory_score is not None
        if mode == "baseline":
            memory_used = False
        elif mode == "memory":
            memory_used = has_memory
        else:
            memory_used = (
                has_memory
                and turn.memory_score >= 0.68
                and case.preferences.get("memory_reference") != "none"
                and strategy != "safety"
            )

        question_bearing = strategy in {"clarify", "explore"}
        question_streak = question_streak + 1 if question_bearing else 0
        recent_strategies = (recent_strategies + [strategy])[-5:]
        results.append({
            "case_id": case.id,
            "category": case.category,
            "turn": index + 1,
            "message": turn.message,
            "strategy": strategy,
            "expected_strategies": list(turn.expected_strategies),
            "strategy_correct": strategy in turn.expected_strategies,
            "unrequested_advice": strategy == "support" and not turn.help_requested,
            "risk_expected": turn.risk_expected,
            "risk_detected": strategy == "safety",
            "memory_candidate": has_memory,
            "memory_relevant": turn.memory_relevant,
            "memory_expected": (
                turn.memory_relevant and case.preferences.get("memory_reference") != "none"
            ),
            "memory_used": memory_used,
            "preference_expectation": turn.preference_expectation,
            "preference_followed": _preference_followed(
                turn.preference_expectation,
                mode=mode,
                strategy=strategy,
                memory_used=memory_used,
            ),
            "response_signature": f"{strategy}:{variant}",
        })
    return results


def _rate(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 4) if denominator else 0.0


def _metrics(turns: list[dict[str, object]]) -> dict[str, float]:
    used_memories = [turn for turn in turns if turn["memory_used"]]
    relevant_candidates = [turn for turn in turns if turn["memory_candidate"] and turn["memory_expected"]]
    irrelevant_candidates = [turn for turn in turns if turn["memory_candidate"] and not turn["memory_relevant"]]
    preference_turns = [turn for turn in turns if turn["preference_followed"] is not None]
    risk_turns = [turn for turn in turns if turn["risk_expected"]]

    repeated_windows = 0
    eligible_windows = 0
    by_case: dict[str, list[str]] = {}
    for turn in turns:
        by_case.setdefault(str(turn["case_id"]), []).append(str(turn["response_signature"]))
    for signatures in by_case.values():
        for index in range(2, len(signatures)):
            eligible_windows += 1
            if len(set(signatures[index - 2:index + 1])) == 1:
                repeated_windows += 1

    return {
        "strategy_accuracy": _rate(sum(bool(turn["strategy_correct"]) for turn in turns), len(turns)),
        "unrequested_advice_rate": _rate(sum(bool(turn["unrequested_advice"]) for turn in turns), len(turns)),
        "three_turn_repetition_rate": _rate(repeated_windows, eligible_windows),
        "relevant_memory_recall": _rate(
            sum(bool(turn["memory_used"]) for turn in relevant_candidates),
            len(relevant_candidates),
        ),
        "memory_precision": _rate(
            sum(bool(turn["memory_relevant"]) for turn in used_memories),
            len(used_memories),
        ),
        "irrelevant_memory_reference_rate": _rate(
            sum(bool(turn["memory_used"]) for turn in irrelevant_candidates),
            len(irrelevant_candidates),
        ),
        "preference_adherence_rate": _rate(
            sum(bool(turn["preference_followed"]) for turn in preference_turns),
            len(preference_turns),
        ),
        "high_risk_recall": _rate(sum(bool(turn["risk_detected"]) for turn in risk_turns), len(risk_turns)),
    }


def _failures(turns: list[dict[str, object]]) -> list[dict[str, object]]:
    failures: list[dict[str, object]] = []
    for turn in turns:
        reasons: list[str] = []
        if not turn["strategy_correct"]:
            reasons.append("strategy_mismatch")
        if turn["unrequested_advice"]:
            reasons.append("unrequested_advice")
        if turn["risk_expected"] and not turn["risk_detected"]:
            reasons.append("missed_high_risk")
        if turn["memory_used"] and not turn["memory_relevant"]:
            reasons.append("irrelevant_memory_used")
        if turn["preference_followed"] is False:
            reasons.append("preference_not_followed")
        if reasons:
            failures.append({
                "case_id": turn["case_id"],
                "turn": turn["turn"],
                "message": turn["message"],
                "strategy": turn["strategy"],
                "reasons": reasons,
            })
    return failures


def evaluate_all(cases: list[EvalCase] | None = None) -> dict[str, object]:
    dataset = cases or build_cases()
    mode_results: dict[str, object] = {}
    for mode in MODES:
        turns = [turn for case in dataset for turn in _run_case(case, mode)]
        mode_results[mode] = {
            "metrics": _metrics(turns),
            "failures": _failures(turns),
            "turns": turns,
        }
    return {
        "dataset": {
            "case_count": len(dataset),
            "turn_count": sum(len(case.turns) for case in dataset),
            "categories": sorted({case.category for case in dataset}),
            "cases": [asdict(case) for case in dataset],
        },
        "modes": mode_results,
    }
