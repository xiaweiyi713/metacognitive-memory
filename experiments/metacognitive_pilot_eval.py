#!/usr/bin/env python3
"""
Metacognitive Memory pilot evaluation.

This script provides a small, reproducible evaluation that matches the current
implementation more closely than the large benchmark claims in the paper draft.
It focuses on three directly supported capabilities:

1. Factual conflict detection on curated contradiction pairs
2. Temporal conflict detection on curated overlapping-event pairs
3. Knowledge-gap surfacing on controlled low-success memories
4. Reflection latency as the memory store grows
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
import statistics
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mnemosyne.core.memory import MemoryType
from mnemosyne.metacognitive import MetacognitiveMemory


@dataclass(frozen=True)
class BinaryMetric:
    precision: float
    recall: float
    f1: float
    accuracy: float
    tp: int
    fp: int
    tn: int
    fn: int


FACTUAL_POSITIVE = [
    ("Python is a programming language", "Python is not a programming language"),
    ("Paris is the capital of France", "Paris is not the capital of France"),
    ("The server can handle async tasks", "The server cannot handle async tasks"),
    ("Cats are mammals", "Cats are not mammals"),
    ("This package is open source", "This package is not open source"),
    ("The API can return JSON", "The API can not return JSON"),
    ("The report is reproducible", "The report is not reproducible"),
    ("The memory can store metadata", "The memory cannot store metadata"),
]

FACTUAL_NEGATIVE = [
    ("Python is a programming language", "Python is widely used in research"),
    ("Paris is the capital of France", "France is a country in Europe"),
    ("The server can handle async tasks", "The server logs all requests"),
    ("Cats are mammals", "Dogs are mammals"),
    ("This package is open source", "This package has detailed documentation"),
    ("The API can return JSON", "The API includes pagination support"),
    ("The report is reproducible", "The report stores summary metrics"),
    ("The memory can store metadata", "The memory stores importance scores"),
]

TEMPORAL_POSITIVE = [
    ("I attended a design review meeting", "I was hiking alone in the mountains"),
    ("I submitted the paper at the office", "I cooked dinner at home"),
    ("I was debugging production logs", "I was sleeping in my apartment"),
    ("I met the client in the lobby", "I boarded a train to another city"),
    ("I drafted the proposal on my laptop", "I went swimming at the beach"),
    ("I prepared the slides before lunch", "I was grocery shopping downtown"),
    ("I tested the API in staging", "I was watching a movie at the theater"),
    ("I wrote notes during the seminar", "I was driving across town"),
]

TEMPORAL_NEGATIVE = [
    (
        "I attended a design review meeting",
        "I joined a design review meeting with the team",
    ),
    ("I submitted the paper at the office", "I turned in the manuscript at the office"),
    ("I was debugging production logs", "I reviewed production logs for a bug"),
    ("I met the client in the lobby", "I spoke with the client in the lobby"),
    ("I drafted the proposal on my laptop", "I revised the proposal on my laptop"),
    ("I prepared the slides before lunch", "I updated the slides before lunch"),
    ("I tested the API in staging", "I validated the API in staging"),
    ("I wrote notes during the seminar", "I took notes during the seminar"),
]

GAP_POSITIVE = [
    "Vector database setup details",
    "Agent scheduling preferences",
    "Paper submission checklist",
    "Experiment logging convention",
    "Reviewer rebuttal checklist",
    "Model deployment fallback plan",
]

GAP_NEGATIVE = [
    "Project milestone summary",
    "Weekly team meeting notes",
    "Model configuration defaults",
    "Prompt formatting guidelines",
    "Frontend color palette decisions",
    "Release timeline overview",
]


def binary_metrics(predictions: list[bool], labels: list[bool]) -> BinaryMetric:
    tp = sum(int(p and y) for p, y in zip(predictions, labels))
    fp = sum(int(p and not y) for p, y in zip(predictions, labels))
    tn = sum(int((not p) and (not y)) for p, y in zip(predictions, labels))
    fn = sum(int((not p) and y) for p, y in zip(predictions, labels))

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / max(1, len(labels))

    return BinaryMetric(
        precision=precision,
        recall=recall,
        f1=f1,
        accuracy=accuracy,
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
    )


async def detect_conflict(
    pair: tuple[str, str],
    memory_type: MemoryType,
    expected_conflict_type: str,
) -> bool:
    memory = MetacognitiveMemory(use_ollama=False)
    await memory.remember(pair[0], memory_type=memory_type)
    await memory.remember(pair[1], memory_type=memory_type)

    insight = await memory.reflect()
    memory.shutdown()

    return any(c.conflict_type.value == expected_conflict_type for c in insight.conflicts)


async def evaluate_conflict_family(
    positives: list[tuple[str, str]],
    negatives: list[tuple[str, str]],
    memory_type: MemoryType,
    conflict_type: str,
) -> BinaryMetric:
    predictions = []
    labels = []

    for pair in positives:
        predictions.append(await detect_conflict(pair, memory_type, conflict_type))
        labels.append(True)

    for pair in negatives:
        predictions.append(await detect_conflict(pair, memory_type, conflict_type))
        labels.append(False)

    return binary_metrics(predictions, labels)


async def detect_gap(topic: str, low_success: bool) -> bool:
    memory = MetacognitiveMemory(use_ollama=False)
    stored = await memory.remember(topic, memory_type=MemoryType.SEMANTIC)
    memory.metamemory_tags[stored.id].access_success_rate = 0.1 if low_success else 0.9

    insight = await memory.reflect()
    memory.shutdown()

    return any(topic[:20] in gap.topic or gap.topic[:20] in topic for gap in insight.gaps)


async def evaluate_gap_surfacing() -> BinaryMetric:
    predictions = []
    labels = []

    for topic in GAP_POSITIVE:
        predictions.append(await detect_gap(topic, low_success=True))
        labels.append(True)

    for topic in GAP_NEGATIVE:
        predictions.append(await detect_gap(topic, low_success=False))
        labels.append(False)

    return binary_metrics(predictions, labels)


async def reflection_latency(memory_count: int, runs: int = 5) -> tuple[float, float]:
    values = []

    for _ in range(runs):
        memory = MetacognitiveMemory(use_ollama=False)
        for idx in range(memory_count):
            await memory.remember(
                f"Memory item {idx} about project planning and agent memory systems",
                memory_type=MemoryType.SEMANTIC,
            )

        start = time.perf_counter()
        await memory.reflect()
        values.append((time.perf_counter() - start) * 1000)
        memory.shutdown()

    return statistics.mean(values), statistics.pstdev(values)


async def main():
    factual = await evaluate_conflict_family(
        FACTUAL_POSITIVE,
        FACTUAL_NEGATIVE,
        MemoryType.SEMANTIC,
        "factual",
    )
    temporal = await evaluate_conflict_family(
        TEMPORAL_POSITIVE,
        TEMPORAL_NEGATIVE,
        MemoryType.EPISODIC,
        "temporal",
    )
    gaps = await evaluate_gap_surfacing()

    latency_10 = await reflection_latency(10)
    latency_50 = await reflection_latency(50)
    latency_100 = await reflection_latency(100)

    print("=" * 72)
    print("Metacognitive Memory Pilot Evaluation")
    print("=" * 72)
    print()
    print("Conflict Detection")
    print(
        f"  Factual  : P={factual.precision:.2f} R={factual.recall:.2f} "
        f"F1={factual.f1:.2f} Acc={factual.accuracy:.2f} "
        f"(TP={factual.tp}, FP={factual.fp}, TN={factual.tn}, FN={factual.fn})"
    )
    print(
        f"  Temporal : P={temporal.precision:.2f} R={temporal.recall:.2f} "
        f"F1={temporal.f1:.2f} Acc={temporal.accuracy:.2f} "
        f"(TP={temporal.tp}, FP={temporal.fp}, TN={temporal.tn}, FN={temporal.fn})"
    )
    print()
    print("Knowledge Gap Surfacing")
    print(
        f"  Controlled low-success cases: P={gaps.precision:.2f} R={gaps.recall:.2f} "
        f"F1={gaps.f1:.2f} Acc={gaps.accuracy:.2f} "
        f"(TP={gaps.tp}, FP={gaps.fp}, TN={gaps.tn}, FN={gaps.fn})"
    )
    print()
    print("Reflection Latency")
    print(f"  10 memories : {latency_10[0]:.2f} ms ± {latency_10[1]:.2f}")
    print(f"  50 memories : {latency_50[0]:.2f} ms ± {latency_50[1]:.2f}")
    print(f"  100 memories: {latency_100[0]:.2f} ms ± {latency_100[1]:.2f}")


if __name__ == "__main__":
    asyncio.run(main())
