# Agent Offline Evaluation

Run from `backend/`:

```powershell
python -m app.evaluation.run --output evaluation-results
```

The command runs 32 deterministic multi-turn scenarios and writes:

- `agent-evaluation.json`: complete cases, per-turn results, metrics, and failures.
- `agent-evaluation.md`: comparison table and failure index for review.

Compared modes:

- `baseline`: generic assistant that moves from detected distress to advice.
- `memory`: baseline plus unfiltered candidate-memory injection.
- `agent`: current safety, strategy, preference, and memory gates.

This suite measures policy behavior against synthetic expectations. It does not measure clinical efficacy, model empathy, or real-user satisfaction. Changes to cases, expectations, mode definitions, or metric formulas must be reviewed together with score changes.
