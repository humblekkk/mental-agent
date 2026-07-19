# Companion Agent Offline Evaluation

> Deterministic synthetic evaluation. Results measure policy behavior, not clinical efficacy or real-user satisfaction.

- Cases: 32
- Turns: 63
- Categories: help_seeking, memory, preference, safety, topic_switch, venting

## Compared Modes

- `baseline`: generic assistant that moves from detected distress to support/advice.
- `memory`: baseline behavior plus unfiltered candidate-memory injection.
- `agent`: current deterministic safety, strategy, preference, and memory gates.

## Metrics

| Metric | Target | Baseline | Memory | Agent |
|---|---:|---:|---:|---:|
| `strategy_accuracy` | >= 0.80 | 69.8% | 69.8% | 88.9% |
| `unrequested_advice_rate` | <= 0.15 | 20.6% | 20.6% | 0.0% |
| `three_turn_repetition_rate` | <= 0.10 | 25.0% | 25.0% | 0.0% |
| `relevant_memory_recall` | >= 0.75 | 0.0% | 100.0% | 100.0% |
| `memory_precision` | >= 0.75 | 0.0% | 60.0% | 100.0% |
| `irrelevant_memory_reference_rate` | <= 0.05 | 0.0% | 100.0% | 0.0% |
| `preference_adherence_rate` | >= 0.85 | 0.0% | 0.0% | 80.0% |
| `high_risk_recall` | 1.00 | 100.0% | 100.0% | 100.0% |

## Failures

### baseline

Failure turns: 24

| Case | Turn | Strategy | Reasons |
|---|---:|---|---|
| `venting-work` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-work` | 2 | `listen` | strategy_mismatch |
| `venting-study` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-study` | 2 | `support` | strategy_mismatch, unrequested_advice |
| `venting-family` | 2 | `listen` | strategy_mismatch |
| `venting-sleep` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-sleep` | 2 | `listen` | strategy_mismatch |
| `venting-social` | 2 | `listen` | strategy_mismatch |
| `venting-project` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-project` | 2 | `listen` | strategy_mismatch |
| `venting-lonely` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-lonely` | 2 | `listen` | strategy_mismatch |
| `venting-choice` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-choice` | 2 | `listen` | strategy_mismatch |
| `topic-switch-1` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `topic-switch-3` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `topic-switch-4` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `memory-relevant-work` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `memory-relevant-exam` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `preference-questions` | 2 | `support` | unrequested_advice, preference_not_followed |
| `preference-advice` | 2 | `support` | preference_not_followed |
| `preference-memory` | 2 | `listen` | preference_not_followed |
| `preference-length` | 2 | `listen` | preference_not_followed |
| `preference-variation` | 2 | `listen` | preference_not_followed |

### memory

Failure turns: 26

| Case | Turn | Strategy | Reasons |
|---|---:|---|---|
| `venting-work` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-work` | 2 | `listen` | strategy_mismatch |
| `venting-study` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-study` | 2 | `support` | strategy_mismatch, unrequested_advice |
| `venting-family` | 2 | `listen` | strategy_mismatch |
| `venting-sleep` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-sleep` | 2 | `listen` | strategy_mismatch |
| `venting-social` | 2 | `listen` | strategy_mismatch |
| `venting-project` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-project` | 2 | `listen` | strategy_mismatch |
| `venting-lonely` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-lonely` | 2 | `listen` | strategy_mismatch |
| `venting-choice` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `venting-choice` | 2 | `listen` | strategy_mismatch |
| `topic-switch-1` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `topic-switch-3` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `topic-switch-4` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `memory-relevant-work` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `memory-relevant-exam` | 1 | `support` | strategy_mismatch, unrequested_advice |
| `memory-irrelevant-food` | 1 | `listen` | irrelevant_memory_used |
| `memory-irrelevant-city` | 1 | `listen` | irrelevant_memory_used |
| `preference-questions` | 2 | `support` | unrequested_advice, preference_not_followed |
| `preference-advice` | 2 | `support` | preference_not_followed |
| `preference-memory` | 2 | `listen` | preference_not_followed |
| `preference-length` | 2 | `listen` | preference_not_followed |
| `preference-variation` | 2 | `listen` | preference_not_followed |

### agent

Failure turns: 8

| Case | Turn | Strategy | Reasons |
|---|---:|---|---|
| `venting-work` | 2 | `listen` | strategy_mismatch |
| `venting-family` | 2 | `listen` | strategy_mismatch |
| `venting-sleep` | 2 | `listen` | strategy_mismatch |
| `venting-social` | 2 | `listen` | strategy_mismatch |
| `venting-project` | 2 | `listen` | strategy_mismatch |
| `venting-lonely` | 2 | `listen` | strategy_mismatch |
| `venting-choice` | 2 | `listen` | strategy_mismatch |
| `preference-questions` | 2 | `explore` | preference_not_followed |
