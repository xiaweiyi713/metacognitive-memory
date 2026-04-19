import asyncio
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mnemosyne.core.memory import MemoryType
from mnemosyne.metacognitive import MetacognitiveMemory


async def main():
    memory = MetacognitiveMemory(use_ollama=False)

    await memory.remember(
        "The package is open source",
        memory_type=MemoryType.SEMANTIC,
    )
    await memory.remember(
        "The package is not open source",
        memory_type=MemoryType.SEMANTIC,
    )

    insight = await memory.reflect()

    print("Reflection summary")
    print(f"  conflicts: {len(insight.conflicts)}")
    print(f"  gaps: {len(insight.gaps)}")
    print(f"  suggestions: {len(insight.improvement_suggestions)}")

    memory.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
