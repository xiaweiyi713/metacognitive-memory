"""
元认知反思系统

实现"关于记忆的记忆"（Metamemory）
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import asyncio
import uuid

from mnemosyne.mnemosyne import MnemosyneMemory
from mnemosyne.core.memory import Memory, MemoryType


class ConflictType(str, Enum):
    """冲突类型"""
    FACTUAL = "factual"  # 事实矛盾
    TEMPORAL = "temporal"  # 时间矛盾
    SEMANTIC = "semantic"  # 语义矛盾
    CAUSAL = "causal"  # 因果矛盾


@dataclass
class MemoryConflict:
    """
    记忆冲突

    检测到两条或更多记忆之间存在矛盾
    """
    conflict_id: str
    conflict_type: ConflictType
    conflicting_memories: List[Memory]
    detected_at: datetime = field(default_factory=datetime.now)
    severity: float = 0.5  # 0-1, 严重程度
    description: str = ""
    suggested_resolution: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "conflict_id": self.conflict_id,
            "conflict_type": self.conflict_type.value,
            "conflicting_memory_ids": [m.id for m in self.conflicting_memories],
            "detected_at": self.detected_at.isoformat(),
            "severity": self.severity,
            "description": self.description,
            "suggested_resolution": self.suggested_resolution,
        }


@dataclass
class KnowledgeGap:
    """
    知识缺口

    Agent 识别出自己缺少的关键知识
    """
    gap_id: str
    topic: str  # 缺失的主题
    related_memories: List[Memory]  # 相关的记忆（提到了但不知道）
    importance: float  # 0-1, 重要性
    detected_at: datetime = field(default_factory=datetime.now)
    suggested_queries: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gap_id": self.gap_id,
            "topic": self.topic,
            "related_memory_ids": [m.id for m in self.related_memories],
            "importance": self.importance,
            "detected_at": self.detected_at.isoformat(),
            "suggested_queries": self.suggested_queries,
        }


@dataclass
class MetamemoryTag:
    """
    元记忆标签

    为记忆添加关于"记忆本身"的信息
    """
    memory_id: str
    confidence_level: float  # 0-1, 置信度
    source_reliability: float  # 0-1, 来源可靠性
    last_validated: datetime
    validation_count: int = 0
    access_success_rate: float = 1.0  # 检索成功率

    def to_dict(self) -> Dict[str, Any]:
        return {
            "memory_id": self.memory_id,
            "confidence_level": self.confidence_level,
            "source_reliability": self.source_reliability,
            "last_validated": self.last_validated.isoformat(),
            "validation_count": self.validation_count,
            "access_success_rate": self.access_success_rate,
        }


@dataclass
class ReflectionInsight:
    """
    反思洞察

    反思周期的输出结果
    """
    reflection_id: str
    timestamp: datetime = field(default_factory=datetime.now)

    # 检测到的问题
    conflicts: List[MemoryConflict] = field(default_factory=list)
    gaps: List[KnowledgeGap] = field(default_factory=list)

    # 统计信息
    total_memories_reflected: int = 0
    confidence_distribution: Dict[str, float] = field(default_factory=dict)

    # 改进建议
    improvement_suggestions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "reflection_id": self.reflection_id,
            "timestamp": self.timestamp.isoformat(),
            "conflicts": [c.to_dict() for c in self.conflicts],
            "gaps": [g.to_dict() for g in self.gaps],
            "total_memories_reflected": self.total_memories_reflected,
            "confidence_distribution": self.confidence_distribution,
            "improvement_suggestions": self.improvement_suggestions,
        }


class MetacognitiveMemory(MnemosyneMemory):
    """
    元认知记忆系统

    扩展 MnemosyneMemory，添加反思能力
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 元认知存储
        self.metamemory_tags: Dict[str, MetamemoryTag] = {}
        self.reflection_history: List[ReflectionInsight] = []

        # 配置
        self.reflection_interval = 3600  # 每小时反思一次
        self.confidence_threshold = 0.5  # 置信度阈值

    async def remember(self, content: str, **kwargs) -> Memory:
        """
        重写 remember 方法，添加元记忆标签
        """
        # 调用父类方法
        memory = await super().remember(content, **kwargs)

        # 创建元记忆标签
        metamemory = MetamemoryTag(
            memory_id=memory.id,
            confidence_level=kwargs.get("confidence", 0.5),
            source_reliability=kwargs.get("reliability", 0.5),
            last_validated=datetime.now(),
            validation_count=0,
        )

        self.metamemory_tags[memory.id] = metamemory

        return memory

    async def reflect(self) -> ReflectionInsight:
        """
        反思周期：分析自己的记忆系统

        Returns:
            ReflectionInsight: 反思洞察
        """
        import uuid

        reflection_id = str(uuid.uuid4())
        insight = ReflectionInsight(reflection_id=reflection_id)

        # 1. 检测冲突
        insight.conflicts = await self._detect_conflicts()

        # 2. 识别知识缺口
        insight.gaps = await self._identify_knowledge_gaps()

        # 3. 分析置信度分布
        insight.confidence_distribution = await self._analyze_confidence_distribution()

        # 4. 统计信息
        insight.total_memories_reflected = len(self._long_term_memories)

        # 5. 生成改进建议
        insight.improvement_suggestions = await self._generate_improvement_suggestions(insight)

        # 保存到历史
        self.reflection_history.append(insight)

        return insight

    async def _detect_conflicts(self) -> List[MemoryConflict]:
        """
        检测记忆冲突

        Returns:
            List[MemoryConflict]: 检测到的冲突列表
        """
        conflicts = []
        memories = list(self._long_term_memories.values())

        # 1. 事实冲突检测（基于语义相似度）
        for i, mem1 in enumerate(memories):
            for mem2 in memories[i + 1 :]:
                # 只检查同类型记忆
                if mem1.memory_type != mem2.memory_type:
                    continue

                # 计算语义相似度
                similarity = await self._compute_semantic_similarity(mem1, mem2)

                # 如果相似但内容相反，可能存在冲突。
                # 上界保留少量冗余空间，避免轻量 embedding 下的近重复冲突被漏掉。
                if 0.65 < similarity < 0.98:
                    conflict = await self._analyze_potential_conflict(mem1, mem2)
                    if conflict:
                        conflicts.append(conflict)

        # 2. 时间冲突检测（情景记忆）
        episodic_memories = [
            m for m in memories if m.memory_type == MemoryType.EPISODIC
        ]
        temporal_conflicts = await self._detect_temporal_conflicts(episodic_memories)
        conflicts.extend(temporal_conflicts)

        return conflicts

    async def _compute_semantic_similarity(
        self, mem1: Memory, mem2: Memory
    ) -> float:
        """
        计算两条记忆的语义相似度

        Returns:
            float: 0-1 之间的相似度
        """
        if not mem1.embedding or not mem2.embedding:
            return 0.0

        # 余弦相似度
        import numpy as np

        vec1 = np.array(mem1.embedding)
        vec2 = np.array(mem2.embedding)

        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    async def _analyze_potential_conflict(
        self, mem1: Memory, mem2: Memory
    ) -> Optional[MemoryConflict]:
        """
        分析潜在冲突

        使用 LLM 判断两条记忆是否真的冲突
        """
        # 简化版：基于关键词冲突检测
        content1_lower = mem1.content.lower()
        content2_lower = mem2.content.lower()

        # 检测否定词
        negative_pairs = [
            ("是", "不是"),
            ("会", "不会"),
            ("能", "不能"),
            ("喜欢", "不喜欢"),
            ("is", "is not"),
            ("are", "are not"),
            ("can", "cannot"),
            ("can", "can not"),
            ("has", "has not"),
            ("does", "does not"),
            ("yes", "no"),
            ("true", "false"),
        ]

        for pos, neg in negative_pairs:
            if pos in content1_lower and neg in content2_lower:
                return MemoryConflict(
                    conflict_id=str(uuid.uuid4()),
                    conflict_type=ConflictType.FACTUAL,
                    conflicting_memories=[mem1, mem2],
                    severity=0.7,
                    description=f"潜在事实冲突：'{mem1.content[:50]}...' vs '{mem2.content[:50]}...'",
                )
            elif neg in content1_lower and pos in content2_lower:
                return MemoryConflict(
                    conflict_id=str(uuid.uuid4()),
                    conflict_type=ConflictType.FACTUAL,
                    conflicting_memories=[mem1, mem2],
                    severity=0.7,
                    description=f"潜在事实冲突：'{mem1.content[:50]}...' vs '{mem2.content[:50]}...'",
                )

        return None

    async def _detect_temporal_conflicts(
        self, episodic_memories: List[Memory]
    ) -> List[MemoryConflict]:
        """
        检测时间冲突

        检查是否在同一时间发生了不同的事件
        """
        conflicts = []

        # 按时间排序
        sorted_memories = sorted(
            episodic_memories, key=lambda m: m.created_at, reverse=True
        )

        # 检查时间重叠
        for i, mem1 in enumerate(sorted_memories):
            for mem2 in sorted_memories[i + 1 : i + 5]:  # 只检查最近的5条
                time_diff = abs((mem1.created_at - mem2.created_at).total_seconds())

                # 如果时间戳非常接近（1分钟内）但内容差异大
                if time_diff < 60 and await self._content_dissimilarity(mem1, mem2):
                    conflicts.append(
                        MemoryConflict(
                            conflict_id=str(uuid.uuid4()),
                            conflict_type=ConflictType.TEMPORAL,
                            conflicting_memories=[mem1, mem2],
                            severity=0.5,
                            description=f"时间戳冲突：{mem1.created_at} 同时有两个事件",
                        )
                    )

        return conflicts

    async def _content_dissimilarity(self, mem1: Memory, mem2: Memory) -> bool:
        """
        判断内容是否差异大
        """
        similarity = await self._compute_semantic_similarity(mem1, mem2)
        return similarity < 0.5

    async def _identify_knowledge_gaps(self) -> List[KnowledgeGap]:
        """
        识别知识缺口

        基于记忆内容和访问模式，找出 Agent 缺少的知识
        """
        gaps = []

        # 1. 基于访问失败识别缺口
        for memory in self._long_term_memories.values():
            metamemory = self.metamemory_tags.get(memory.id)

            if metamemory and metamemory.access_success_rate < 0.3:
                # 这个记忆经常检索失败，可能是表达不清楚
                gaps.append(
                    KnowledgeGap(
                        gap_id=str(uuid.uuid4()),
                        topic=memory.content[:50],
                        related_memories=[memory],
                        importance=memory.importance,
                        suggested_queries=[
                            f"什么是{memory.content[:20]}?",
                            f"解释{memory.content[:20]}",
                        ],
                    )
                )

        # 2. 基于关键词密度识别缺口
        # 提取所有高频关键词，检查是否有相关记忆
        keyword_freq = await self._extract_keywords()
        for keyword, freq in keyword_freq.items():
            if freq > 3:  # 高频词
                # 检查是否有相关记忆
                related = await self.recall(query=keyword, top_k=1)
                if not related or related[0].relevance_score < 0.3:
                    gaps.append(
                        KnowledgeGap(
                            gap_id=str(uuid.uuid4()),
                            topic=keyword,
                            related_memories=[],
                            importance=0.7,
                            suggested_queries=[f"关于{keyword}的信息", f"{keyword}是什么"],
                        )
                    )

        return gaps[:5]  # 返回前5个缺口

    async def _extract_keywords(self) -> Dict[str, int]:
        """
        从所有记忆中提取关键词
        """
        from collections import Counter

        all_text = " ".join(
            [m.content for m in self._long_term_memories.values()]
        )

        # 简单分词（中文+英文）
        import re

        words = re.findall(r"[\w]+", all_text.lower())

        # 过滤停用词
        stopwords = {
            "的", "了", "在", "是", "我", "有", "和", "就",
            "不", "人", "都", "一", "一个", "上", "也", "很",
            "the", "a", "an", "and", "or", "but", "in", "on",
            "at", "to", "for", "of", "with", "by",
        }

        filtered = [w for w in words if len(w) > 1 and w not in stopwords]

        return dict(Counter(filtered).most_common(20))

    async def _analyze_confidence_distribution(self) -> Dict[str, float]:
        """
        分析置信度分布
        """
        if not self.metamemory_tags:
            return {}

        confidences = [m.confidence_level for m in self.metamemory_tags.values()]

        return {
            "mean": sum(confidences) / len(confidences),
            "min": min(confidences),
            "max": max(confidences),
            "low_confidence_count": sum(1 for c in confidences if c < 0.3),
            "high_confidence_count": sum(1 for c in confidences if c > 0.7),
        }

    async def _generate_improvement_suggestions(
        self, insight: ReflectionInsight
    ) -> List[str]:
        """
        生成改进建议
        """
        suggestions = []

        # 基于冲突
        if insight.conflicts:
            suggestions.append(
                f"检测到 {len(insight.conflicts)} 个记忆冲突，建议进行冲突解决"
            )

        # 基于知识缺口
        if insight.gaps:
            suggestions.append(
                f"发现 {len(insight.gaps)} 个知识缺口，建议主动学习相关主题"
            )

        # 基于置信度
        if insight.confidence_distribution.get("low_confidence_count", 0) > 5:
            suggestions.append(
                "较多低置信度记忆，建议进行记忆验证和强化"
            )

        return suggestions

    async def validate_memory(self, memory_id: str) -> bool:
        """
        验证记忆（更新置信度）

        Args:
            memory_id: 记忆 ID

        Returns:
            验证是否成功
        """
        memory = self._long_term_memories.get(memory_id)
        metamemory = self.metamemory_tags.get(memory_id)

        if not memory or not metamemory:
            return False

        # 更新元记忆
        metamemory.validation_count += 1
        metamemory.last_validated = datetime.now()

        # 根据验证次数提升置信度
        if metamemory.validation_count > 3:
            metamemory.confidence_level = min(1.0, metamemory.confidence_level + 0.1)

        return True

    async def resolve_conflict(
        self, conflict_id: str, resolution: str
    ) -> bool:
        """
        解决冲突

        Args:
            conflict_id: 冲突 ID
            resolution: 解决方案

        Returns:
            是否成功
        """
        # 查找冲突
        conflict = None
        for insight in self.reflection_history:
            for c in insight.conflicts:
                if c.conflict_id == conflict_id:
                    conflict = c
                    break
            if conflict:
                break

        if not conflict:
            return False

        # 创建解决后的新记忆
        resolved_memory = await self.remember(
            content=resolution,
            memory_type=MemoryType.SEMANTIC,
            metadata={"resolved_conflict": conflict_id},
        )

        # 降低冲突记忆的置信度
        for mem in conflict.conflicting_memories:
            if mem.id in self.metamemory_tags:
                self.metamemory_tags[mem.id].confidence_level *= 0.5

        return True

    def get_metacognitive_status(self) -> Dict[str, Any]:
        """
        获取元认知状态
        """
        return {
            "total_metamemory_tags": len(self.metamemory_tags),
            "reflections_performed": len(self.reflection_history),
            "avg_confidence": (
                sum(m.confidence_level for m in self.metamemory_tags.values())
                / len(self.metamemory_tags)
                if self.metamemory_tags
                else 0
            ),
            "recent_conflicts": (
                sum(len(i.conflicts) for i in self.reflection_history[-5:])
                if self.reflection_history
                else 0
            ),
            "knowledge_gaps": (
                sum(len(i.gaps) for i in self.reflection_history[-1:])
                if self.reflection_history
                else 0
            ),
        }
