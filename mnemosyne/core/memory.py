"""
核心记忆数据结构
"""

from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
import uuid


class MemoryType(str, Enum):
    """记忆类型枚举"""

    SENSORY = "sensory"  # 感官记忆
    WORKING = "working"  # 工作记忆
    SHORT_TERM = "short_term"  # 短期记忆
    SEMANTIC = "semantic"  # 语义记忆（事实、概念）
    EPISODIC = "episodic"  # 情景记忆（个人经历）
    PROCEDURAL = "procedural"  # 程序性记忆（技能、操作）


class Memory(BaseModel):
    """
    记忆单元

    基于 cognitive science 的多重记忆模型设计
    """

    # 基础属性
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str  # 记忆内容
    memory_type: MemoryType
    created_at: datetime = Field(default_factory=datetime.now)
    last_accessed: datetime = Field(default_factory=datetime.now)
    access_count: int = 0

    # 认知属性
    importance: float = Field(
        default=0.5, ge=0.0, le=1.0, description="记忆重要性 (0-1)"
    )
    strength: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="记忆强度，影响检索成功率",
    )
    activation: float = Field(
        default=0.0, ge=0.0, le=1.0, description="当前激活水平"
    )

    # 语义属性（用于向量检索）
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    # 关联属性
    associations: List[str] = Field(
        default_factory=list, description="关联的其他记忆 ID"
    )
    tags: List[str] = Field(default_factory=list)

    def touch(self):
        """更新访问时间和计数（用于记忆强化）"""
        self.last_accessed = datetime.now()
        self.access_count += 1

    def decay(self, rate: float = 0.1):
        """
        应用时间衰减（基于遗忘曲线）

        Args:
            rate: 衰减率，默认 0.1
        """
        self.strength = max(0.0, self.strength * (1 - rate))
        self.activation = max(0.0, self.activation - rate)

    def reinforce(self, amount: float = 0.2):
        """
        强化记忆（基于提取练习）

        Args:
            amount: 强化量，默认 0.2
        """
        self.strength = min(1.0, self.strength + amount)
        self.activation = min(1.0, self.activation + amount)

    def add_association(self, memory_id: str):
        """添加关联记忆"""
        if memory_id not in self.associations:
            self.associations.append(memory_id)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "content": self.content,
            "memory_type": self.memory_type.value,
            "created_at": self.created_at.isoformat(),
            "last_accessed": self.last_accessed.isoformat(),
            "access_count": self.access_count,
            "importance": self.importance,
            "strength": self.strength,
            "activation": self.activation,
            "metadata": self.metadata,
            "associations": self.associations,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Memory":
        """从字典创建"""
        if isinstance(data.get("memory_type"), str):
            data["memory_type"] = MemoryType(data["memory_type"])
        if isinstance(data.get("created_at"), str):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if isinstance(data.get("last_accessed"), str):
            data["last_accessed"] = datetime.fromisoformat(data["last_accessed"])
        return cls(**data)


class MemoryQuery(BaseModel):
    """记忆查询"""

    query: str
    memory_type: Optional[MemoryType] = None
    min_strength: float = 0.0
    min_importance: float = 0.0
    time_window: Optional[tuple[datetime, datetime]] = None
    tags: Optional[List[str]] = None
    top_k: int = 10


class MemoryResult(BaseModel):
    """记忆检索结果"""

    memory: Memory
    relevance_score: float
    retrieval_reason: str  # 为什么检索到这条记忆
    retrieval_time: float  # 检索耗时（秒）

    class Config:
        use_enum_values = True
