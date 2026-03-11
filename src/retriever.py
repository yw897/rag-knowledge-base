"""
检索器模块
支持缓存和重排序
"""

from typing import List, Dict
from cachetools import TTLCache, cached
import hashlib
import logging

from .vector_store import VectorStoreManager

logger = logging.getLogger(__name__)


class Retriever:
    """检索器"""
    
    def __init__(self, vectorstore_manager: VectorStoreManager, top_k: int = 3):
        """
        初始化检索器
        
        Args:
            vectorstore_manager: 向量库管理器
            top_k: 返回结果数量
        """
        self.vectorstore = vectorstore_manager
        self.top_k = top_k
        self._cache = TTLCache(maxsize=1000, ttl=3600)  # 1 小时缓存
    
    def _create_cache_key(self, query: str) -> str:
        """生成缓存键"""
        return hashlib.md5(f"{query}:{self.top_k}".encode()).hexdigest()
    
    def search(self, query: str, use_cache: bool = True) -> List[Dict]:
        """
        检索相关文档
        
        Args:
            query: 查询文本
            use_cache: 是否使用缓存
        
        Returns:
            检索结果列表
        """
        cache_key = self._create_cache_key(query)
        
        # 尝试从缓存获取
        if use_cache and cache_key in self._cache:
            logger.debug(f"✓ 缓存命中：{query[:30]}...")
            return self._cache[cache_key]
        
        # 执行检索
        docs = self.vectorstore.search(query, self.top_k)
        
        # 格式化结果
        results = []
        for doc, score in docs:
            results.append({
                'content': doc.page_content,
                'source': doc.metadata.get('source', 'unknown'),
                'file_path': doc.metadata.get('file_path', ''),
                'score': 1 - score  # 转为相似度分数
            })
        
        # 存入缓存
        if use_cache:
            self._cache[cache_key] = results
        
        logger.debug(f"🔍 检索完成：{len(results)} 个结果")
        return results
    
    def clear_cache(self):
        """清空缓存"""
        self._cache.clear()
        logger.info("✓ 检索缓存已清空")


if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)
    from .vector_store import VectorStoreManager
    
    manager = VectorStoreManager()
    retriever = Retriever(manager)
    
    results = retriever.search("测试查询")
    for r in results:
        print(f"来源：{r['source']}, 相似度：{r['score']:.3f}")
        print(f"内容：{r['content'][:100]}...")
