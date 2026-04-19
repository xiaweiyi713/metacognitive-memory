"""
时间衰减和遗忘曲线实现

基于 Ebbinghaus 遗忘曲线
"""

import math
from datetime import datetime, timedelta
from typing import Optional


class EbbinghausDecay:
    """
    Ebbinghaus 遗忘曲线实现

    公式: R(t) = e^(-t/S)

    其中:
    - R(t): t 时刻的记忆保持率
    - t: 时间
    - S: 记忆强度 (strength)
    """

    @staticmethod
    def decay_factor(
        created_at: datetime,
        current_at: Optional[datetime] = None,
        strength: float = 0.5,
    ) -> float:
        """
        计算衰减因子

        Args:
            created_at: 记忆创建时间
            current_at: 当前时间（默认为现在）
            strength: 记忆强度 (0-1)

        Returns:
            衰减后的记忆强度 (0-1)
        """
        if current_at is None:
            current_at = datetime.now()

        # 时间差（小时）
        time_diff = (current_at - created_at).total_seconds() / 3600

        # 强度转化为衰减常数（强度越高，衰减越慢）
        # S 范围 [0.1, 10] 小时的半衰期
        S = 0.1 + strength * 10

        # 计算衰减
        decayed = math.exp(-time_diff / S)

        # 限制在 [0, 1] 范围
        return max(0.0, min(1.0, decayed))

    @staticmethod
    def predict_recall(
        memory: "Memory",
        future_time: Optional[datetime] = None,
    ) -> float:
        """
        预测未来时刻的回忆概率

        Args:
            memory: 记忆对象
            future_time: 未来时间点

        Returns:
            回忆概率 (0-1)
        """
        base_strength = memory.strength * memory.activation
        decay = EbbinghausDecay.decay_factor(
            memory.created_at, future_time, memory.strength
        )
        return base_strength * decay

    @staticmethod
    def optimal_review_time(
        memory: "Memory", target_recall: float = 0.8
    ) -> datetime:
        """
        计算最佳复习时间（保持目标回忆概率）

        Args:
            memory: 记忆对象
            target_recall: 目标回忆概率

        Returns:
            建议复习时间
        """
        strength = 0.1 + memory.strength * 10
        # 反向求解 t = -S * ln(R)
        hours_until_review = -strength * math.log(target_recall / memory.strength)

        return memory.created_at + timedelta(hours=hours_until_review)


class SpacedRepetition:
    """
    间隔重复算法

    用于优化复习时机
    """

    @staticmethod
    def super2_schedule(
        ease_factor: float = 2.5, interval: float = 1.0, quality: float = 3.0
    ) -> tuple[float, float]:
        """
        Super-2 SM-2 算法（简化版）

        Args:
            ease_factor: 难度因子
            interval: 当前间隔（天）
            quality: 回忆质量 (0-5)

        Returns:
            (新间隔, 新难度因子)
        """
        # 更新难度因子
        new_ease = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        new_ease = max(1.3, new_ease)  # 最小 1.3

        # 计算新间隔
        if quality < 3:
            # 回忆失败，重置间隔
            new_interval = 1.0
        else:
            # 回忆成功，增加间隔
            if interval == 1.0:
                new_interval = 6.0
            else:
                new_interval = interval * new_ease

        return new_interval, new_ease
