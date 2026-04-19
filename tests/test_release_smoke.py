import asyncio
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mnemosyne.core.memory import MemoryType
from mnemosyne.metacognitive import MetacognitiveMemory


def test_release_recall_smoke():
    async def run_test():
        memory = MetacognitiveMemory(use_ollama=False)
        await memory.remember(
            "Python is a programming language",
            memory_type=MemoryType.SEMANTIC,
        )
        results = await memory.recall("programming language", top_k=3)
        memory.shutdown()
        assert results

    asyncio.run(run_test())


def test_release_factual_conflict_smoke():
    async def run_test():
        memory = MetacognitiveMemory(use_ollama=False)
        await memory.remember(
            "The API can return JSON",
            memory_type=MemoryType.SEMANTIC,
        )
        await memory.remember(
            "The API can not return JSON",
            memory_type=MemoryType.SEMANTIC,
        )

        insight = await memory.reflect()
        memory.shutdown()

        assert any(c.conflict_type.value == "factual" for c in insight.conflicts)

    asyncio.run(run_test())


def test_release_gap_smoke():
    async def run_test():
        memory = MetacognitiveMemory(use_ollama=False)
        stored = await memory.remember(
            "Reviewer rebuttal checklist",
            memory_type=MemoryType.SEMANTIC,
        )
        memory.metamemory_tags[stored.id].access_success_rate = 0.1

        insight = await memory.reflect()
        memory.shutdown()

        assert any("Reviewer rebuttal checklist" in gap.topic for gap in insight.gaps)

    asyncio.run(run_test())
