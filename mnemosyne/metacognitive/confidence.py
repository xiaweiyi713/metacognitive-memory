"""
置信度评估器

评估记忆的可靠性和置信度
"""

from typing import Dict, Any, List
from datetime import datetime, timedelta
import asyncio

from mnemosyne.core.memory import Memory


class ConfidenceAssessor:
    """
    置信度评估器

    基于多个因素评估记忆的置信度
    """

    def __init__(self):
        # 权重配置
        self.weights = {
            "source_reliability": 0.3,
            "recency": 0.2,
            "access_frequency": 0.2,
            "consistency": 0.2,
            "importance": 0.1,
        }

    async def assess(self, memory: Memory, context: Dict[str, Any] = None) -> float:
        """
        评估记忆的置信度

        Args:
            memory: 要评估的记忆
            context: 上下文信息

        Returns:
            置信度分数 (0-1)
        """
        scores = {}

        # 1. 来源可靠性
        scores["source_reliability"] = await self._assess_source_reliability(
            memory, context
        )

        # 2. 时效性
        scores["recency"] = await self._assess_recency(memory)

        # 3. 访问频率
        scores["access_frequency"] = await self._assess_access_frequency(memory)

        # 4. 一致性
        scores["consistency"] = await self._assess_consistency(memory, context)

        # 5. 重要性
        scores["importance"] = memory.importance

        # 加权平均
        confidence = sum(
            scores[factor] * self.weights[factor] for factor in scores
        )

        return max(0.0, min(1.0, confidence))

    async def _assess_source_reliability(
        self, memory: Memory, context: Dict[str, Any] = None
    ) -> float:
        """
        评估来源可靠性
        """
        # 检查元数据中的来源信息
        source = memory.metadata.get("source", "unknown")

        # 来源可靠性评分
        source_reliability = {
            "verified": 1.0,  # 已验证
            "expert": 0.9,  # 专家来源
            "peer_reviewed": 0.85,  # 同行评审
            "reputable": 0.8,  # 信誉来源
            "user": 0.6,  # 用户输入
            "unknown": 0.5,  # 未知
            "unverified": 0.3,  # 未验证
        }

        return source_reliability.get(source, 0.5)

    async def _assess_recency(self, memory: Memory) -> float:
        """
        评估时效性

        最近的记忆置信度更高
        """
        age = (datetime.now() - memory.created_at).total_seconds() / 3600  # 小时

        # 指数衰减
        if age < 1:
            return 1.0
        elif age < 24:
            return 0.9
        elif age < 168:  # 一周
            return 0.7
        elif age < 720:  # 一个月
            return 0.5
        else:
            return 0.3

    async def _assess_access_frequency(self, memory: Memory) -> float:
        """
        评估访问频率

        频繁访问的记忆置信度更高
        """
        if memory.access_count == 0:
            return 0.3
        elif memory.access_count < 3:
            return 0.5
        elif memory.access_count < 10:
            return 0.7
        else:
            return 1.0

    async def _assess_consistency(
        self, memory: Memory, context: Dict[str, Any] = None
    ) -> float:
        """
        评估一致性

        检查记忆与其他记忆的一致性
        """
        # 如果提供了其他记忆，检查一致性
        if context and "other_memories" in context:
            other_memories = context["other_memories"]

            # 简化版：检查是否有明显冲突
            # 实际应该使用更复杂的一致性检查
            return 0.8  # 默认值

        return 0.8

    async def batch_assess(
        self, memories: List[Memory], context: Dict[str, Any] = None
    ) -> Dict[str, float]:
        """
        批量评估置信度

        Args:
            memories: 记忆列表
            context: 上下文

        Returns:
            记忆ID到置信度的映射
        """
        results = {}

        for memory in memories:
            confidence = await self.assess(memory, context)
            results[memory.id] = confidence

        return results

    def update_weights(self, new_weights: Dict[str, float]):
        """
        更新评估权重

        Args:
            new_weights: 新的权重配置
        """
        for factor, weight in new_weights.items():
            if factor in self.weights:
                self.weights[factor] = weight
