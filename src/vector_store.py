"""
向量数据库管理模块
使用 Chroma（本地运行，免费）
"""

from pathlib import Path
from typing import List, Optional
from langchain_community.vectorstores import Chroma
from langchain.schema import Document
import logging

from .chunk_strategy import DocumentLoader, ChunkStrategy

logger = logging.getLogger(__name__)


class LocalEmbeddings:
    """本地 Embedding 模型"""
    
    def __init__(self, model_name: str = "BAAI/bge-m3", device: str = "cpu"):
        """
        初始化本地 Embedding 模型
        
        Args:
            model_name: 模型名称，默认 BAAI/bge-m3
            device: 运行设备，cpu 或 cuda
        """
        from langchain_community.embeddings import HuggingFaceEmbeddings
        
        self.model_name = model_name
        self.device = device
        self._model = None
        self._embedding = None
    
    @property
    def model(self):
        """懒加载模型"""
        if self._model is None:
            logger.info(f"🔧 加载 Embedding 模型：{self.model_name}")
            logger.info("   ⏱️  首次运行会下载模型（约 1GB），请耐心等待...")
            
            self._model = HuggingFaceEmbeddings(
                model_name=self.model_name,
                model_kwargs={'device': self.device},
                encode_kwargs={'normalize_embeddings': True}
            )
            
            logger.info("✓ 模型加载完成")
        return self._model
    
    @property
    def embedding(self):
        """获取 embedding 实例"""
        return self.model
    
    def embed_query(self, text: str) -> List[float]:
        """将文本转换为向量"""
        return self.model.embed_query(text)
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """批量将文本转换为向量"""
        return self.model.embed_documents(texts)
    
    def get_dimension(self) -> int:
        """获取向量维度"""
        return 1024


class VectorStoreManager:
    """向量数据库管理器"""
    
    def __init__(
        self,
        persist_dir: str = './chroma_db',
        collection_name: str = 'rag_knowledge',
        chunk_size: int = 600,
        chunk_overlap: int = 100
    ):
        """
        初始化向量数据库
        
        Args:
            persist_dir: 持久化目录
            collection_name: 集合名称
            chunk_size: 分块大小
            chunk_overlap: 分块重叠
        """
        self.persist_dir = Path(persist_dir)
        self.collection_name = collection_name
        self.chunk_strategy = ChunkStrategy(chunk_size, chunk_overlap)
        self._vectorstore = None
        self._embeddings = None
    
    @property
    def embeddings(self):
        """懒加载 embedding 模型"""
        if self._embeddings is None:
            self._embeddings = LocalEmbeddings()
        return self._embeddings
    
    @property
    def vectorstore(self):
        """懒加载向量库"""
        if self._vectorstore is None:
            if not self.persist_dir.exists():
                logger.warning(f"向量库不存在：{self.persist_dir}")
                return None
            
            self._vectorstore = Chroma(
                persist_directory=str(self.persist_dir),
                collection_name=self.collection_name,
                embedding_function=self.embeddings.model
            )
            logger.info("✓ 向量库加载完成")
        return self._vectorstore
    
    def create(self, docs_folder: str = './docs') -> bool:
        """
        创建向量数据库
        
        Args:
            docs_folder: 文档文件夹路径
        
        Returns:
            是否成功
        """
        logger.info("=" * 50)
        logger.info("🚀 开始创建向量知识库")
        logger.info("=" * 50)
        
        # 1. 加载文档
        logger.info("\n📂 步骤 1/4: 加载文档...")
        loader = DocumentLoader(docs_folder)
        documents = loader.load_all()
        
        if not documents:
            logger.error("❌ 没有文档可处理，请先在 docs/ 文件夹放入文件")
            return False
        
        # 2. 切分文本
        logger.info(f"\n✂️ 步骤 2/4: 切分文本（共 {len(documents)} 个片段）...")
        chunks = self.chunk_strategy.split_documents(documents)
        
        # 3. 获取 embedding 模型
        logger.info("\n🔧 步骤 3/4: 初始化 Embedding 模型...")
        embeddings = self.embeddings
        
        # 4. 创建向量库
        logger.info(f"\n💾 步骤 4/4: 向量化并存入数据库...")
        logger.info("   ⏱️  首次向量化较慢，请耐心等待...")
        
        self._vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings.model,
            persist_directory=str(self.persist_dir),
            collection_name=self.collection_name
        )
        
        stats = loader.get_stats()
        logger.info("\n" + "=" * 50)
        logger.info(f"✅ 向量库创建完成！")
        logger.info(f"📊 统计：{len(chunks)} 个片段 | 存储：{self.persist_dir}")
        logger.info(f"📄 文档数：{stats['total_documents']} | 总字符：{stats['total_chars']:,}")
        logger.info("=" * 50)
        
        return True
    
    def search(self, query: str, top_k: int = 3):
        """检索相关文档"""
        if self.vectorstore is None:
            return []
        
        docs = self.vectorstore.similarity_search_with_score(query, k=top_k)
        return docs
    
    def clear(self):
        """清空向量库"""
        import shutil
        if self.persist_dir.exists():
            shutil.rmtree(self.persist_dir)
            logger.info(f"✓ 向量库已清空：{self.persist_dir}")
    
    def rebuild(self, docs_folder: str = './docs'):
        """重建向量库"""
        self.clear()
        return self.create(docs_folder)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    manager = VectorStoreManager()
    manager.create()
