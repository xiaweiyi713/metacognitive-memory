"""
记忆重要性评估

基于多种因素评估记忆的重要性
"""

import re
from typing import List


class ImportanceEvaluator:
    """
    记忆重要性评估器

    考虑因素：
    1. 内容特征（长度、关键词）
    2. 情感色彩
    3. 新奇性
    4. 实用性
    """

    # 高重要性关键词（可扩展）
    HIGH_IMPORTANCE_KEYWORDS = [
        "重要",
        "关键",
        "必须",
        "紧急",
        "错误",
        "失败",
        "成功",
        "学习",
        "核心",
        "基础",
        "原理",
        "critical",
        "important",
        "error",
        "failure",
        "success",
        "learn",
        "core",
        "fundamental",
    ]

    # 技术术语（通常更重要）
    TECHNICAL_PATTERNS = [
        r"\bAPI\b",
        r"\bHTTP\b",
        r"\bSQL\b",
        r"\bJSON\b",
        r"\bXML\b",
        r"\bBUG\b",
        r"\bFIX\b",
    ]

    @classmethod
    def evaluate(
        cls,
        content: str,
        tags: List[str] = None,
        metadata: dict = None,
    ) -> float:
        """
        评估记忆重要性 (0-1)

        Args:
            content: 记忆内容
            tags: 标签
            metadata: 元数据

        Returns:
            重要性分数 (0-1)
        """
        score = 0.5  # 基础分

        # 1. 长度因素（中等长度最重要）
        length = len(content)
        if 50 <= length <= 500:
            score += 0.1
        elif length > 500:
            score += 0.05

        # 2. 关键词匹配
        content_lower = content.lower()
        keyword_matches = sum(
            1 for kw in cls.HIGH_IMPORTANCE_KEYWORDS if kw.lower() in content_lower
        )
        score += min(0.3, keyword_matches * 0.1)

        # 3. 技术术语
        tech_matches = sum(
            1 for pattern in cls.TECHNICAL_PATTERNS if re.search(pattern, content, re.I)
        )
        score += min(0.2, tech_matches * 0.05)

        # 4. 标签因素
        if tags:
            if "重要" in tags or "important" in tags:
                score += 0.2
            if "紧急" in tags or "urgent" in tags:
                score += 0.15

        # 5. 元数据因素
        if metadata:
            if metadata.get("is_error"):
                score += 0.15
            if metadata.get("is_solution"):
                score += 0.1
            if metadata.get("user_rating"):
                # 用户评分 (1-5)
                score += (metadata["user_rating"] - 3) * 0.05

        # 限制在 [0, 1]
        return max(0.0, min(1.0, score))

    @classmethod
    def update_importance(
        cls,
        memory: "Memory",
        access_context: dict = None,
    ) -> float:
        """
        基于访问模式更新重要性

        Args:
            memory: 记忆对象
            access_context: 访问上下文

        Returns:
            更新后的重要性
        """
        # 访问频率影响
        if memory.access_count > 10:
            memory.importance = min(1.0, memory.importance + 0.05)
        elif memory.access_count > 5:
            memory.importance = min(1.0, memory.importance + 0.02)

        # 最近访问影响
        from datetime import datetime, timedelta

        if (datetime.now() - memory.last_accessed) < timedelta(hours=1):
            memory.importance = min(1.0, memory.importance + 0.03)

        # 上下文相关性
        if access_context:
            if access_context.get("user_explicitly_requested"):
                memory.importance = min(1.0, memory.importance + 0.1)
            if access_context.get("led_to_solution"):
                memory.importance = min(1.0, memory.importance + 0.08)

        return memory.importance
