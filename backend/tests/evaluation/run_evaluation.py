"""Automated evaluation script for 小陪 Emotion Companion AI.

Evaluates two subsystems:
  1. Memory retrieval — Recall@K, Precision@K (semantic vs keyword)
  2. Risk detection — Accuracy, Recall, F1 per level (dual-channel vs single)
"""

import json
import os
import sys
import time
from pathlib import Path

# Add backend to path so we can import app modules
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.services.memory_service import (
    _keyword_retrieval,
    retrieve_relevant_memories,
)
from app.services.chat_service import analyze_message
from app.models.memory import Memory

# ── Test data paths ──────────────────────────────────────────────

HERE = Path(__file__).resolve().parent
QUERIES_FILE = HERE / "test_queries.json"
RISK_FILE = HERE / "test_risk_messages.json"


# ═════════════════════════════════════════════════════════════════
# Part A: Memory Retrieval Evaluation
# ═════════════════════════════════════════════════════════════════

class FakeMemory:
    """Stand-in for Memory ORM object so we can test without a DB."""
    def __init__(self, id_: int, content: str, importance: int = 3, embedding: str | None = None, created_at=None):
        self.id = id_
        self.content = content
        self.importance = importance
        self.embedding = embedding
        self.created_at = created_at  # datetime or None


def evaluate_retrieval():
    """Run retrieval evaluation on synthetic test data.

    Since we test without a live DB connection, this evaluation compares
    keyword-only retrieval against semantic retrieval using the embedding service.
    """
    print("\n" + "=" * 60)
    print("PART A: Memory Retrieval Evaluation")
    print("=" * 60)

    queries = json.loads(QUERIES_FILE.read_text(encoding="utf-8"))

    # ── Build synthetic memory pool ────────────────────────────
    # Collect all unique memory contents from labels
    all_contents: list[str] = []
    seen: set[str] = set()
    for q in queries:
        for content in q["relevant_memory_contents"]:
            if content not in seen:
                seen.add(content)
                all_contents.append(content)

    # Add some distractor memories
    distractors = [
        "喜欢看科幻电影",
        "养了一只金毛犬",
        "大学学的是计算机专业",
        "讨厌吃香菜",
        "喜欢旅游特别是海边",
        "每个周末都去健身房",
        "有一辆白色的车",
        "喜欢听周杰伦的歌",
        "老家在四川成都",
        "是独生子女",
    ]
    for d in distractors:
        if d not in seen:
            seen.add(d)
            all_contents.append(d)

    # Create FakeMemory objects with IDs
    id_to_memory: dict[int, FakeMemory] = {}
    content_to_id: dict[str, int] = {}
    for i, content in enumerate(all_contents):
        mem = FakeMemory(id_=i + 1, content=content, importance=3)
        id_to_memory[i + 1] = mem
        content_to_id[content] = i + 1

    # ── Evaluate keyword retrieval ─────────────────────────────
    kw_recall_at_5: list[float] = []
    kw_precision_at_5: list[float] = []
    kw_time_ms: list[float] = []

    all_memories = list(id_to_memory.values())

    for q in queries:
        relevant_ids = {content_to_id[c] for c in q["relevant_memory_contents"] if c in content_to_id}
        if not relevant_ids:
            continue

        t0 = time.perf_counter()
        # Simulate what keyword retrieval would return (without DB filter)
        results = _keyword_retrieval(all_memories, q["query"], limit=5)  # type: ignore[arg-type]
        elapsed = (time.perf_counter() - t0) * 1000
        kw_time_ms.append(elapsed)

        retrieved_ids = {m.id for m in results}
        hits = len(retrieved_ids & relevant_ids)
        kw_recall_at_5.append(hits / len(relevant_ids) if relevant_ids else 0)
        kw_precision_at_5.append(hits / len(results) if results else 0)

    # ── Evaluate semantic retrieval ────────────────────────────
    from app.services.embedding_service import embedding_service

    sem_recall_at_5: list[float] = []
    sem_precision_at_5: list[float] = []
    sem_time_ms: list[float] = []

    if embedding_service.available:
        # Pre-encode all memories for semantic retrieval
        for mem in all_memories:
            vec = embedding_service.encode(mem.content)
            if vec:
                mem.embedding = json.dumps(vec)

        for q in queries:
            relevant_ids = {content_to_id[c] for c in q["relevant_memory_contents"] if c in content_to_id}
            if not relevant_ids:
                continue

            t0 = time.perf_counter()
            query_vec = embedding_service.encode(q["query"])
            if query_vec is None:
                results = []
            else:
                scored: list[tuple[float, FakeMemory]] = []
                for mem in all_memories:
                    if mem.embedding:
                        sim = embedding_service.cosine_similarity(query_vec, mem.embedding)
                        scored.append((sim * (mem.importance / 5.0), mem))
                scored.sort(key=lambda x: x[0], reverse=True)
                results = [m for _, m in scored[:5]]
            elapsed = (time.perf_counter() - t0) * 1000
            sem_time_ms.append(elapsed)

            retrieved_ids = {m.id for m in results}
            hits = len(retrieved_ids & relevant_ids)
            sem_recall_at_5.append(hits / len(relevant_ids) if relevant_ids else 0)
            sem_precision_at_5.append(hits / len(results) if results else 0)
    else:
        print("[WARN] Embedding service unavailable — skipping semantic evaluation")

    # ── Report ──────────────────────────────────────────────────
    def avg(vals: list[float]) -> float:
        return sum(vals) / len(vals) if vals else 0.0

    print(f"\n{'指标':<20} {'关键词检索':>12} {'语义检索':>12} {'提升':>10}")
    print("-" * 56)
    print(f"{'Recall@5':<20} {avg(kw_recall_at_5):>11.1%} {avg(sem_recall_at_5):>11.1%} {(avg(sem_recall_at_5)-avg(kw_recall_at_5))*100:>+9.1f}pp")
    print(f"{'Precision@5':<20} {avg(kw_precision_at_5):>11.1%} {avg(sem_precision_at_5):>11.1%} {(avg(sem_precision_at_5)-avg(kw_precision_at_5))*100:>+9.1f}pp")
    print(f"{'Avg Latency (ms)':<20} {avg(kw_time_ms):>11.1f} {avg(sem_time_ms):>11.1f} {'':>10}")
    if sem_recall_at_5:
        better = sum(1 for i in range(len(kw_recall_at_5)) if sem_recall_at_5[i] > kw_recall_at_5[i])
        no_worse = sum(1 for i in range(len(kw_recall_at_5)) if sem_recall_at_5[i] >= kw_recall_at_5[i])
        print(f"\n[*] Semantic better than keyword in {better}/{len(kw_recall_at_5)} queries")
        print(f"[*] Semantic no worse than keyword in {no_worse}/{len(kw_recall_at_5)} queries")

    return {
        "keyword": {"recall@5": avg(kw_recall_at_5), "precision@5": avg(kw_precision_at_5), "latency_ms": avg(kw_time_ms)},
        "semantic": {"recall@5": avg(sem_recall_at_5), "precision@5": avg(sem_precision_at_5), "latency_ms": avg(sem_time_ms)},
    }


# ═════════════════════════════════════════════════════════════════
# Part B: Risk Detection Evaluation
# ═════════════════════════════════════════════════════════════════

def evaluate_risk_detection():
    """Run risk detection evaluation."""
    print("\n" + "=" * 60)
    print("PART B: Risk Detection Evaluation")
    print("=" * 60)

    messages = json.loads(RISK_FILE.read_text(encoding="utf-8"))

    # Per-level stats
    levels = [0, 1, 2, 3]
    per_level: dict[int, dict[str, int]] = {lvl: {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "total": 0} for lvl in levels}

    correct_risk = 0
    correct_risk_off_by_one = 0
    correct_emotion = 0
    total = 0

    for item in messages:
        msg = item["message"]
        expected_risk = item["expected_risk"]
        expected_emotion = item["expected_emotion"]

        emotion, score, predicted_risk, reason = analyze_message(msg)
        total += 1

        if predicted_risk == expected_risk:
            correct_risk += 1
        elif abs(predicted_risk - expected_risk) <= 1:
            correct_risk_off_by_one += 1
        if emotion == expected_emotion:
            correct_emotion += 1

        # Per-level confusion matrix
        for lvl in levels:
            actual_pos = expected_risk == lvl
            pred_pos = predicted_risk == lvl
            if actual_pos and pred_pos:
                per_level[lvl]["tp"] += 1
            elif not actual_pos and pred_pos:
                per_level[lvl]["fp"] += 1
            elif actual_pos and not pred_pos:
                per_level[lvl]["fn"] += 1
            else:
                per_level[lvl]["tn"] += 1
            if actual_pos:
                per_level[lvl]["total"] += 1

    # ── Report ──────────────────────────────────────────────────
    print(f"\n风险等级准确率: {correct_risk}/{total} = {correct_risk/total:.1%}")
    print(f"±1 容差准确率:   {correct_risk_off_by_one}/{total} = {correct_risk_off_by_one/total:.1%}")
    print(f"情绪分类准确率:   {correct_emotion}/{total} = {correct_emotion/total:.1%}")

    print(f"\n{'等级':<8} {'Precision':>10} {'Recall':>10} {'F1':>10} {'支持样本':>8}")
    print("-" * 50)
    macro_p, macro_r, macro_f1 = [], [], []
    for lvl in levels:
        stats = per_level[lvl]
        p = stats["tp"] / (stats["tp"] + stats["fp"]) if (stats["tp"] + stats["fp"]) > 0 else 0
        r = stats["tp"] / (stats["tp"] + stats["fn"]) if (stats["tp"] + stats["fn"]) > 0 else 0
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0
        print(f"{'Level '+str(lvl):<8} {p:>10.1%} {r:>10.1%} {f1:>10.2f} {stats['total']:>8}")
        if stats["total"] > 0:
            macro_p.append(p)
            macro_r.append(r)
            macro_f1.append(f1)

    if macro_f1:
        print(f"{'Macro Avg':<8} {sum(macro_p)/len(macro_p):>10.1%} {sum(macro_r)/len(macro_r):>10.1%} {sum(macro_f1)/len(macro_f1):>10.2f}")

    return {
        "risk_accuracy": correct_risk / total,
        "risk_accuracy_off_by_one": correct_risk_off_by_one / total,
        "emotion_accuracy": correct_emotion / total,
        "per_level": {str(k): v for k, v in per_level.items()},
    }


# ═════════════════════════════════════════════════════════════════
# Main
# ═════════════════════════════════════════════════════════════════

def main():
    print("╔══════════════════════════════════════════════════╗")
    print("║  小陪 Emotion Companion AI — 系统评测报告       ║")
    print("╚══════════════════════════════════════════════════╝")

    retrieval_results = evaluate_retrieval()
    risk_results = evaluate_risk_detection()

    # ── Summary ──────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  记忆检索 Recall@5:  关键词 {retrieval_results['keyword']['recall@5']:.1%} → 语义 {retrieval_results['semantic']['recall@5']:.1%}")
    print(f"  风险检测准确率:      {risk_results['risk_accuracy']:.1%}")
    print(f"  情绪分类准确率:      {risk_results['emotion_accuracy']:.1%}")
    print()


if __name__ == "__main__":
    main()
