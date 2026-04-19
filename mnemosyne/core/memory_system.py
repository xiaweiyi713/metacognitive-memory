"""
记忆系统抽象接口
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from mnemosyne.core.memory import Memory, MemoryQuery, MemoryResult


class MemorySystem(ABC):
    """
    记忆系统抽象基类

    所有记忆系统（感官、工作、短期、长期）都应该实现这个接口
    """

    @abstractmethod
    async def store(self, memory: Memory) -> bool:
        """
        存储记忆

        Args:
            memory: 要存储的记忆

        Returns:
            是否存储成功
        """
        pass

    @abstractmethod
    async def retrieve(
        self, query: MemoryQuery, **kwargs
    ) -> List[MemoryResult]:
        """
        检索记忆

        Args:
            query: 查询条件
            **kwargs: 额外参数

        Returns:
            检索结果列表
        """
        pass

    @abstractmethod
    async def update(self, memory_id: str, **updates) -> bool:
        """
        更新记忆

        Args:
            memory_id: 记忆 ID
            **updates: 要更新的字段

        Returns:
            是否更新成功
        """
        pass

    @abstractmethod
    async def delete(self, memory_id: str) -> bool:
        """
        删除记忆

        Args:
            memory_id: 记忆 ID

        Returns:
            是否删除成功
        """
        pass

    @abstractmethod
    async def get(self, memory_id: str) -> Optional[Memory]:
        """
        获取指定记忆

        Args:
            memory_id: 记忆 ID

        Returns:
            记忆对象，不存在则返回 None
        """
        pass

    @abstractmethod
    async def list_all(self, **filters) -> List[Memory]:
        """
        列出所有记忆

        Args:
            **filters: 过滤条件

        Returns:
            记忆列表
        """
        pass

    @abstractmethod
    async def count(self, **filters) -> int:
        """
        统计记忆数量

        Args:
            **filters: 过滤条件

        Returns:
            记忆数量
        """
        pass

    @abstractmethod
    def clear(self):
        """清空所有记忆"""
        pass


class WorkingMemory(MemorySystem):
    """
    工作记忆系统

    特点：
    - 容量有限（7±2 项）
    - 持续时间短（几秒到几分钟）
    - 快速访问
    - 基于激活度管理
    """

    CAPACITY = 7  # 工作记忆容量（经典认知心理学结论）

    def __init__(self):
        self._memories: dict[str, Memory] = {}
        self._activation_queue: List[str] = []  # 按激活度排序

    async def store(self, memory: Memory) -> bool:
        """存储到工作记忆，超出容量时淘汰最不活跃的"""
        # 容量检查
        if len(self._memories) >= self.CAPACITY:
            self._evict_least_active()

        self._memories[memory.id] = memory
        self._update_activation(memory.id)
        return True

    async def retrieve(
        self, query: MemoryQuery, **kwargs
    ) -> List[MemoryResult]:
        """检索当前活跃的记忆"""
        results = []
        for memory in self._memories.values():
            # 应用过滤条件
            if query.memory_type and memory.memory_type != query.memory_type:
                continue
            if memory.strength < query.min_strength:
                continue
            if memory.importance < query.min_importance:
                continue

            # 简单的文本匹配（工作记忆不进行语义检索）
            if query.query.lower() in memory.content.lower():
                results.append(
                    MemoryResult(
                        memory=memory,
                        relevance_score=memory.activation,
                        retrieval_reason="working_memory_active",
                        retrieval_time=0.001,
                    )
                )

        return sorted(results, key=lambda x: x.relevance_score, reverse=True)[
            : query.top_k
        ]

    async def update(self, memory_id: str, **updates) -> bool:
        if memory_id in self._memories:
            memory = self._memories[memory_id]
            for key, value in updates.items():
                setattr(memory, key, value)
            self._update_activation(memory_id)
            return True
        return False

    async def delete(self, memory_id: str) -> bool:
        if memory_id in self._memories:
            del self._memories[memory_id]
            if memory_id in self._activation_queue:
                self._activation_queue.remove(memory_id)
            return True
        return False

    async def get(self, memory_id: str) -> Optional[Memory]:
        memory = self._memories.get(memory_id)
        if memory:
            memory.touch()
            self._update_activation(memory_id)
        return memory

    async def list_all(self, **filters) -> List[Memory]:
        return list(self._memories.values())

    async def count(self, **filters) -> int:
        return len(self._memories)

    def clear(self):
        self._memories.clear()
        self._activation_queue.clear()

    def _update_activation(self, memory_id: str):
        """更新激活队列"""
        if memory_id in self._activation_queue:
            self._activation_queue.remove(memory_id)
        self._activation_queue.insert(0, memory_id)

    def _evict_least_active(self):
        """淘汰最不活跃的记忆（模拟遗忘）"""
        if self._activation_queue:
            evicted_id = self._activation_queue.pop()
            if evicted_id in self._memories:
                del self._memories[evicted_id]
