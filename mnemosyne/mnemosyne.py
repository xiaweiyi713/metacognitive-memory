"""
Mnemosyne 主记忆系统

整合所有记忆系统和认知机制
"""

import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime

from mnemosyne.core.memory import Memory, MemoryType, MemoryQuery, MemoryResult
from mnemosyne.core.memory_system import MemorySystem, WorkingMemory
from mnemosyne.models.embeddings import EmbeddingModel, OllamaEmbedding, MockEmbedding
from mnemosyne.storage.vector_store import VectorStore
from mnemosyne.utils.time_decay import EbbinghausDecay
from mnemosyne.utils.importance import ImportanceEvaluator


class MnemosyneMemory:
    """
    Mnemosyne 记忆系统

    整合多种记忆类型和认知机制：
    - 感官记忆（临时缓冲）
    - 工作记忆（当前上下文）
    - 短期记忆（近期事件）
    - 长期记忆（持久化）
    """

    def __init__(
        self,
        embedding_model: Optional[EmbeddingModel] = None,
        vector_store: Optional[VectorStore] = None,
        use_ollama: bool = True,
    ):
        """
        初始化记忆系统

        Args:
            embedding_model: Embedding 模型（默认使用 Ollama）
            vector_store: 向量存储（默认使用 Chroma）
            use_ollama: 是否使用 Ollama（False 时使用 Mock）
        """
        # 初始化 Embedding 模型
        if embedding_model is None:
            if use_ollama:
                self.embedding_model = OllamaEmbedding()
            else:
                self.embedding_model = MockEmbedding()
        else:
            self.embedding_model = embedding_model

        # 初始化存储
        self.vector_store = vector_store or VectorStore()

        # 初始化记忆系统
        self.working_memory = WorkingMemory()
        self._long_term_memories: Dict[str, Memory] = {}

        # 认知机制
        self.importance_evaluator = ImportanceEvaluator()
        self.decay_model = EbbinghausDecay()

        # 后台任务控制
        self._running = False
        self._consolidation_task = None

    async def remember(
        self,
        content: str,
        memory_type: MemoryType = MemoryType.EPISODIC,
        importance: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> Memory:
        """
        存储记忆（编码 → 工作记忆 → 巩固到长期记忆）

        Args:
            content: 记忆内容
            memory_type: 记忆类型
            importance: 重要性（自动评估）
            metadata: 元数据
            tags: 标签

        Returns:
            创建的记忆对象
        """
        # 启动后台任务（如果还未启动）
        if not self._running and self._consolidation_task is None:
            self._running = True
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    self._consolidation_task = loop.create_task(self._consolidation_loop())
            except RuntimeError:
                pass  # 没有事件循环，跳过

        # 创建记忆对象
        memory = Memory(
            content=content,
            memory_type=memory_type,
            metadata=metadata or {},
            tags=tags or [],
        )

        # 评估重要性
        if importance is not None:
            memory.importance = importance
        else:
            memory.importance = self.importance_evaluator.evaluate(
                content, tags, metadata
            )

        # 生成 Embedding
        try:
            memory.embedding = await self.embedding_model.encode(content)
        except Exception as e:
            print(f"Embedding 生成失败: {e}")
            memory.embedding = None

        # 存储到工作记忆
        await self.working_memory.store(memory)

        # 同时存储到长期记忆
        await self._store_long_term(memory)

        return memory

    async def recall(
        self,
        query: str,
        memory_type: Optional[MemoryType] = None,
        top_k: int = 10,
        min_strength: float = 0.0,
    ) -> List[MemoryResult]:
        """
        检索记忆（语义检索 + 联想检索）

        Args:
            query: 查询文本
            memory_type: 记忆类型过滤
            top_k: 返回数量
            min_strength: 最小强度

        Returns:
            检索结果列表
        """
        # 1. 检查工作记忆
        working_results = await self.working_memory.retrieve(
            MemoryQuery(
                query=query,
                memory_type=memory_type,
                min_strength=min_strength,
                top_k=top_k,
            )
        )

        # 2. 语义检索长期记忆
        try:
            query_embedding = await self.embedding_model.encode(query)
            vector_results = self.vector_store.query(
                query_embedding=query_embedding,
                top_k=top_k,
                where={"memory_type": memory_type.value} if memory_type else None,
            )

            # 3. 合并结果
            results = list(working_results)  # 工作记忆结果

            for vr in vector_results:
                memory_id = vr["id"]
                memory = self._long_term_memories.get(memory_id)

                if memory and memory.strength >= min_strength:
                    # 应用时间衰减
                    decay_factor = self.decay_model.decay_factor(
                        memory.created_at, strength=memory.strength
                    )

                    # 更新记忆状态
                    memory.touch()

                    results.append(
                        MemoryResult(
                            memory=memory,
                            relevance_score=(1 - vr["distance"]) * decay_factor,
                            retrieval_reason="semantic_similarity",
                            retrieval_time=0.0,
                        )
                    )
        except Exception as e:
            print(f"语义检索失败: {e}")
            results = list(working_results)

        # 4. 按相关性排序
        results.sort(key=lambda x: x.relevance_score, reverse=True)

        return results[:top_k]

    async def reinforce(self, memory_id: str, amount: float = 0.2):
        """
        强化记忆（提取练习）

        Args:
            memory_id: 记忆 ID
            amount: 强化量
        """
        memory = self._long_term_memories.get(memory_id)
        if memory:
            memory.reinforce(amount)
            memory.touch()

            # 更新重要性
            self.importance_evaluator.update_importance(
                memory, {"user_explicitly_requested": True}
            )

            # 同步到向量存储
            await self._update_long_term(memory)

    async def forget(self, memory_id: str):
        """
        遗忘记忆（删除或降低强度）

        Args:
            memory_id: 记忆 ID
        """
        memory = self._long_term_memories.get(memory_id)
        if memory:
            # 应用衰减
            memory.decay(rate=0.3)

            # 如果强度太低，删除
            if memory.strength < 0.1:
                del self._long_term_memories[memory_id]
                self.vector_store.delete(memory_id)
            else:
                await self._update_long_term(memory)

    async def get_memory(self, memory_id: str) -> Optional[Memory]:
        """获取指定记忆"""
        return self._long_term_memories.get(memory_id)

    async def list_memories(
        self, memory_type: Optional[MemoryType] = None
    ) -> List[Memory]:
        """列出所有记忆"""
        memories = list(self._long_term_memories.values())

        if memory_type:
            memories = [m for m in memories if m.memory_type == memory_type]

        return sorted(memories, key=lambda m: m.created_at, reverse=True)

    def get_status(self) -> Dict[str, Any]:
        """获取记忆系统状态"""
        return {
            "total_memories": len(self._long_term_memories),
            "working_memory_size": len(self.working_memory._memories),
            "memory_types": {
                mt.value: sum(
                    1 for m in self._long_term_memories.values()
                    if m.memory_type == mt
                )
                for mt in MemoryType
            },
            "avg_strength": sum(
                m.strength for m in self._long_term_memories.values()
            )
            / max(1, len(self._long_term_memories)),
            "avg_importance": sum(
                m.importance for m in self._long_term_memories.values()
            )
            / max(1, len(self._long_term_memories)),
        }

    async def _store_long_term(self, memory: Memory):
        """存储到长期记忆"""
        self._long_term_memories[memory.id] = memory

        # 添加到向量存储
        if memory.embedding:
            self.vector_store.add(
                memory_id=memory.id,
                embedding=memory.embedding,
                metadata={
                    "content": memory.content[:1000],  # 限制长度
                    "memory_type": memory.memory_type.value,
                    "importance": memory.importance,
                    "created_at": memory.created_at.isoformat(),
                },
            )

    async def _update_long_term(self, memory: Memory):
        """更新长期记忆"""
        if memory.embedding:
            self.vector_store.update(
                memory_id=memory.id,
                metadata={
                    "content": memory.content[:1000],
                    "memory_type": memory.memory_type.value,
                    "importance": memory.importance,
                    "strength": memory.strength,
                },
            )

    async def _consolidation_loop(self):
        """
        记忆巩固循环（后台任务）

        定期检查并巩固记忆
        """
        while self._running:
            try:
                await asyncio.sleep(300)  # 每 5 分钟运行一次

                # 应用时间衰减
                for memory in list(self._long_term_memories.values()):
                    decay_factor = self.decay_model.decay_factor(
                        memory.created_at, strength=memory.strength
                    )

                    # 更新激活水平
                    memory.activation *= decay_factor

                    # 淘汰弱记忆
                    if memory.strength < 0.1 and memory.access_count < 2:
                        await self.forget(memory.id)

            except Exception as e:
                print(f"巩固循环错误: {e}")

    def shutdown(self):
        """关闭记忆系统"""
        self._running = False

    def __del__(self):
        """析构函数"""
        self.shutdown()
