"""
向量存储后端

使用 Chroma DB 进行语义检索
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional, Any
import numpy as np


class VectorStore:
    """
    向量存储包装类

    提供语义检索能力
    """

    def __init__(
        self,
        collection_name: str = "mnemosyne",
        persist_directory: str = "./data/chroma",
    ):
        """
        初始化向量存储

        Args:
            collection_name: 集合名称
            persist_directory: 持久化目录
        """
        self.client = chromadb.PersistentClient(
            path=persist_directory, settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},  # 余弦相似度
        )

    def add(
        self,
        memory_id: str,
        embedding: List[float],
        metadata: Dict[str, Any],
    ) -> bool:
        """
        添加向量

        Args:
            memory_id: 记忆 ID
            embedding: 向量表示
            metadata: 元数据

        Returns:
            是否成功
        """
        try:
            self.collection.add(
                ids=[memory_id],
                embeddings=[embedding],
                metadatas=[metadata],
            )
            return True
        except Exception as e:
            print(f"向量添加失败: {e}")
            return False

    def query(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        查询相似向量

        Args:
            query_embedding: 查询向量
            top_k: 返回结果数量
            where: 过滤条件

        Returns:
            查询结果列表
        """
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where,
                include=["metadatas", "distances", "documents"],
            )

            # 转换为统一格式
            formatted_results = []
            if results["ids"] and results["ids"][0]:
                for i, memory_id in enumerate(results["ids"][0]):
                    formatted_results.append(
                        {
                            "id": memory_id,
                            "distance": results["distances"][0][i],
                            "metadata": results["metadatas"][0][i]
                            if results["metadatas"]
                            else {},
                            "document": results["documents"][0][i]
                            if results["documents"]
                            else None,
                        }
                    )

            return formatted_results
        except Exception as e:
            print(f"向量查询失败: {e}")
            return []

    def update(
        self,
        memory_id: str,
        embedding: Optional[List[float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        更新向量

        Args:
            memory_id: 记忆 ID
            embedding: 新向量
            metadata: 新元数据

        Returns:
            是否成功
        """
        try:
            update_data = {"ids": [memory_id]}

            if embedding is not None:
                update_data["embeddings"] = [embedding]

            if metadata is not None:
                update_data["metadatas"] = [metadata]

            self.collection.update(**update_data)
            return True
        except Exception as e:
            print(f"向量更新失败: {e}")
            return False

    def delete(self, memory_id: str) -> bool:
        """
        删除向量

        Args:
            memory_id: 记忆 ID

        Returns:
            是否成功
        """
        try:
            self.collection.delete(ids=[memory_id])
            return True
        except Exception as e:
            print(f"向量删除失败: {e}")
            return False

    def clear(self):
        """清空集合"""
        try:
            self.client.delete_collection(name=self.collection.name)
            self.collection = self.client.create_collection(
                name=self.collection.name,
                metadata={"hnsw:space": "cosine"},
            )
        except Exception as e:
            print(f"清空失败: {e}")

    def count(self) -> int:
        """获取向量数量"""
        return self.collection.count()
