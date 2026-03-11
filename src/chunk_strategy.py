"""
Chunk 策略模块
支持 PDF、Word、TXT 格式文档加载和文本切分
"""

from pathlib import Path
from typing import List, Dict
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader
)
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
import logging

logger = logging.getLogger(__name__)


class DocumentLoader:
    """文档加载器"""
    
    SUPPORTED_EXTENSIONS = {
        '.pdf': PyPDFLoader,
        '.docx': Docx2txtLoader,
        '.txt': TextLoader
    }
    
    def __init__(self, folder_path: str = './docs'):
        self.folder_path = Path(folder_path)
    
    def load_all(self) -> List[Document]:
        """加载文件夹中的所有文档"""
        documents = []
        
        if not self.folder_path.exists():
            logger.warning(f"文件夹不存在：{self.folder_path}")
            self.folder_path.mkdir(parents=True, exist_ok=True)
            return documents
        
        for file in self.folder_path.iterdir():
            if file.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                docs = self._load_file(file)
                documents.extend(docs)
            elif file.suffix.lower() not in ['.', '..', '.gitkeep']:
                logger.warning(f"跳过不支持的格式：{file.name}")
        
        logger.info(f"总计加载 {len(documents)} 个文档片段")
        return documents
    
    def _load_file(self, file_path: Path) -> List[Document]:
        """加载单个文件"""
        try:
            loader_class = self.SUPPORTED_EXTENSIONS[file_path.suffix.lower()]
            
            if file_path.suffix.lower() == '.txt':
                loader = loader_class(str(file_path), encoding='utf-8')
            else:
                loader = loader_class(str(file_path))
            
            docs = loader.load()
            
            # 添加来源标记
            for doc in docs:
                doc.metadata['source'] = file_path.name
                doc.metadata['file_path'] = str(file_path.absolute())
            
            logger.info(f"✓ 加载：{file_path.name} ({len(docs)} 个片段)")
            return docs
            
        except Exception as e:
            logger.error(f"❌ 加载失败 {file_path.name}: {e}")
            return []
    
    def get_stats(self) -> Dict:
        """获取文档统计信息"""
        docs = self.load_all()
        
        if not docs:
            return {'total_documents': 0, 'total_chunks': 0, 'total_chars': 0}
        
        return {
            'total_documents': len(set(d.metadata.get('source', '') for d in docs)),
            'total_chunks': len(docs),
            'total_chars': sum(len(d.page_content) for d in docs),
            'avg_chunk_size': sum(len(d.page_content) for d in docs) / len(docs)
        }


class ChunkStrategy:
    """文本切分策略"""
    
    def __init__(self, chunk_size: int = 600, chunk_overlap: int = 100):
        """
        初始化切分策略
        
        Args:
            chunk_size: 分块大小
            chunk_overlap: 分块重叠
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""]
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """切分文档"""
        logger.info(f"✂️ 开始切分文本（共 {len(documents)} 个片段）...")
        chunks = self.splitter.split_documents(documents)
        logger.info(f"✓ 切分完成：{len(chunks)} 个片段")
        return chunks
    
    def split_text(self, text: str) -> List[str]:
        """切分纯文本"""
        return self.splitter.split_text(text)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    loader = DocumentLoader()
    docs = loader.load_all()
    print(f"\n📊 统计：{loader.get_stats()}")
    
    strategy = ChunkStrategy()
    chunks = strategy.split_documents(docs)
    print(f"切分后片段数：{len(chunks)}")
