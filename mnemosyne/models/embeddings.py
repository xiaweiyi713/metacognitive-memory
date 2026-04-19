"""
Embedding 模型接口

支持 Ollama 本地模型和云 API
"""

from abc import ABC, abstractmethod
from typing import List, Optional
import hashlib
import re

import httpx
import numpy as np


class EmbeddingModel(ABC):
    """Embedding 模型抽象接口"""

    @abstractmethod
    async def encode(self, text: str) -> List[float]:
        """
        编码文本为向量

        Args:
            text: 输入文本

        Returns:
            向量表示
        """
        pass

    @abstractmethod
    async def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """
        批量编码

        Args:
            texts: 文本列表

        Returns:
            向量列表
        """
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """向量维度"""
        pass


class OllamaEmbedding(EmbeddingModel):
    """
    Ollama 本地 Embedding 模型

    使用 Ollama API 进行本地推理
    """

    def __init__(
        self,
        model: str = "nomic-embed-text",
        base_url: str = "http://localhost:11434",
    ):
        """
        初始化 Ollama Embedding

        Args:
            model: 模型名称
            base_url: Ollama 服务地址
        """
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.client = httpx.AsyncClient(timeout=60.0)
        self._dimension: Optional[int] = None

    async def encode(self, text: str) -> List[float]:
        """编码单个文本"""
        try:
            response = await self.client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.model, "prompt": text},
            )
            response.raise_for_status()
            data = response.json()

            if self._dimension is None:
                self._dimension = len(data.get("embedding", []))

            return data.get("embedding", [])
        except Exception as e:
            print(f"Ollama 编码失败: {e}")
            # 返回零向量作为 fallback
            if self._dimension:
                return [0.0] * self._dimension
            return [0.0] * 768  # 默认维度

    async def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """批量编码（Ollama 不支持真正的批量，顺序调用）"""
        embeddings = []
        for text in texts:
            embedding = await self.encode(text)
            embeddings.append(embedding)
        return embeddings

    @property
    def dimension(self) -> int:
        """获取向量维度"""
        if self._dimension is None:
            # 默认返回常见维度
            return 768
        return self._dimension

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()

    def __del__(self):
        """析构函数"""
        try:
            import asyncio

            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(self.close())
        except:
            pass


class MockEmbedding(EmbeddingModel):
    """
    Mock Embedding（用于测试）

    使用轻量级词袋哈希向量，而不是纯随机向量。
    这样在本地测试和原型实验中，词汇重叠会反映到向量相似度中，
    更适合作为语义检索和冲突检测的无依赖替代方案。
    """

    def __init__(self, dimension: int = 768):
        self._dimension = dimension
        self._token_pattern = re.compile(r"[\w]+", re.UNICODE)

    async def encode(self, text: str) -> List[float]:
        """生成确定性的轻量词袋哈希向量"""
        vector = np.zeros(self._dimension, dtype=float)

        tokens = self._token_pattern.findall(text.lower())
        if not tokens:
            return vector.tolist()

        for token in tokens:
            digest = hashlib.md5(token.encode("utf-8")).hexdigest()
            index = int(digest[:8], 16) % self._dimension
            sign = 1.0 if int(digest[8:10], 16) % 2 == 0 else -1.0
            vector[index] += sign

        norm = np.linalg.norm(vector)
        if norm > 0:
            vector /= norm

        return vector.tolist()

    async def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """批量编码"""
        return [await self.encode(text) for text in texts]

    @property
    def dimension(self) -> int:
        return self._dimension
