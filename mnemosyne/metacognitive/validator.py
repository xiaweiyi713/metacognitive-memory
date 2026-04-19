"""
记忆验证器

验证记忆的准确性和一致性
"""

from typing import List, Tuple, Optional
import asyncio

from mnemosyne.core.memory import Memory


class MemoryValidator:
    """
    记忆验证器

    检查记忆的准确性、一致性和完整性
    """

    def __init__(self):
        self.validation_history = []

    async def validate(
        self, memory: Memory, reference_sources: List[str] = None
    ) -> Tuple[bool, str]:
        """
        验证记忆

        Args:
            memory: 要验证的记忆
            reference_sources: 参考来源（用于验证）

        Returns:
            (是否有效, 验证消息)
        """
        # 1. 基本完整性检查
        if not self._check_completeness(memory):
            return False, "记忆不完整"

        # 2. 格式验证
        if not self._check_format(memory):
            return False, "记忆格式错误"

        # 3. 逻辑一致性
        if not await self._check_consistency(memory):
            return False, "记忆存在逻辑矛盾"

        # 4. 如果提供了参考来源，进行事实验证
        if reference_sources:
            if not await self._verify_against_sources(memory, reference_sources):
                return False, "记忆与参考来源不一致"

        return True, "验证通过"

    def _check_completeness(self, memory: Memory) -> bool:
        """
        检查完整性
        """
        # 基本字段检查
        if not memory.content or len(memory.content.strip()) == 0:
            return False

        if not memory.memory_type:
            return False

        return True

    def _check_format(self, memory: Memory) -> bool:
        """
        检查格式
        """
        # 内容长度检查
        if len(memory.content) > 10000:  # 过长可能是错误
            return False

        # 特殊字符检查
        if memory.content.count("\x00") > 0:  # 空字符
            return False

        return True

    async def _check_consistency(self, memory: Memory) -> bool:
        """
        检查逻辑一致性
        """
        content_lower = memory.content.lower()

        # 检测明显的自相矛盾
        contradictory_pairs = [
            ("总是", "从不"),
            ("全部", "没有一个"),
            ("是", "不是"),
            ("会", "不会"),
        ]

        for pos, neg in contradictory_pairs:
            if pos in content_lower and neg in content_lower:
                # 可能存在矛盾
                return False

        return True

    async def _verify_against_sources(
        self, memory: Memory, reference_sources: List[str]
    ) -> bool:
        """
        根据参考来源验证

        这里简化处理，实际应该使用更复杂的验证逻辑
        """
        # 检查记忆内容是否包含参考来源中的关键信息
        memory_content_lower = memory.content.lower()

        for source in reference_sources:
            source_lower = source.lower()
            # 简单的关键词匹配
            words = source_lower.split()
            if any(word in memory_content_lower for word in words if len(word) > 3):
                return True

        return False

    async def batch_validate(
        self, memories: List[Memory], reference_sources: List[str] = None
    ) -> List[Tuple[str, bool, str]]:
        """
        批量验证记忆

        Args:
            memories: 记忆列表
            reference_sources: 参考来源

        Returns:
            [(记忆ID, 是否有效, 消息), ...]
        """
        results = []

        for memory in memories:
            is_valid, message = await self.validate(memory, reference_sources)
            results.append((memory.id, is_valid, message))

        return results

    async def cross_validate_memories(
        self, memories: List[Memory]
    ) -> List[Tuple[str, str, float]]:
        """
        交叉验证记忆

        检查记忆之间的一致性

        Args:
            memories: 记忆列表

        Returns:
            [(记忆1_ID, 记忆2_ID, 相似度), ...]
        """
        results = []

        for i, mem1 in enumerate(memories):
            for mem2 in memories[i + 1 :]:
                # 计算相似度
                similarity = await self._compute_similarity(mem1, mem2)

                # 如果相似度高但不完全相同，可能需要验证
                if 0.7 < similarity < 0.95:
                    results.append((mem1.id, mem2.id, similarity))

        return results

    async def _compute_similarity(self, mem1: Memory, mem2: Memory) -> float:
        """
        计算两条记忆的相似度
        """
        # 简化版：基于内容相似度
        # 实际应该使用 embedding

        # 词级 Jaccard 相似度
        words1 = set(mem1.content.lower().split())
        words2 = set(mem2.content.lower().split())

        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union) if union else 0.0
