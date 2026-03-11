#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
RAG 知识库系统主入口
整合检索和生成
"""

import sys
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent))

from .vector_store import VectorStoreManager
from .retriever import Retriever
from .generator import Generator, LLMClient
from .permission_control import PermissionController
from dotenv import load_dotenv

load_dotenv()

# 确保日志目录存在
log_dir = Path('logs')
log_dir.mkdir(parents=True, exist_ok=True)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'rag.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class RAGKnowledgeBase:
    """RAG 知识库系统"""
    
    def __init__(
        self,
        persist_dir: str = './chroma_db',
        top_k: int = 3,
        model: str = "deepseek-chat"
    ):
        """
        初始化 RAG 系统
        
        Args:
            persist_dir: 向量库持久化目录
            top_k: 检索结果数量
            model: LLM 模型名称
        """
        logger.info("🤖 初始化 RAG 知识库系统...")
        
        # 初始化组件
        self.vectorstore = VectorStoreManager(persist_dir=persist_dir)
        self.retriever = Retriever(self.vectorstore, top_k=top_k)
        self.llm = LLMClient(model=model)
        self.generator = Generator(self.llm)
        self.permission = PermissionController()
        
        logger.info("✓ RAG 系统初始化完成")
    
    def query(self, question: str, top_k: Optional[int] = None) -> Dict:
        """
        完整 RAG 查询流程
        
        Args:
            question: 用户问题
            top_k: 检索数量（可选，覆盖默认值）
        
        Returns:
            包含回答、上下文、成本的字典
        """
        start_time = time.time()
        logger.info(f"📥 收到查询：{question[:50]}...")
        
        if top_k is None:
            top_k = self.retriever.top_k
        
        # 1. 检索相关文档
        contexts = self.retriever.search(question, top_k=top_k)
        
        # 2. 生成回答
        result = self.generator.generate(question, contexts)
        
        # 3. 计算耗时
        duration = time.time() - start_time
        
        # 4. 返回结果
        result['duration'] = duration
        result['contexts'] = contexts
        
        logger.info(
            f"✓ 查询完成 | 耗时：{duration:.2f}秒 | "
            f"成本：{result['cost']:.6f}元 | Token: {result['tokens']}"
        )
        
        return result
    
    def create_knowledge_base(self, docs_folder: str = './docs') -> bool:
        """
        创建知识库
        
        Args:
            docs_folder: 文档文件夹路径
        
        Returns:
            是否成功
        """
        return self.vectorstore.create(docs_folder)
    
    def rebuild_knowledge_base(self, docs_folder: str = './docs'):
        """重建知识库"""
        logger.info("🔄 开始重建知识库...")
        self.retriever.clear_cache()
        return self.vectorstore.rebuild(docs_folder)
    
    def get_stats(self) -> Dict:
        """获取系统统计信息"""
        from .chunk_strategy import DocumentLoader
        
        loader = DocumentLoader()
        stats = loader.get_stats()
        
        return {
            'documents': stats['total_documents'],
            'chunks': stats['total_chunks'],
            'total_chars': stats['total_chars'],
            'vectorstore_path': str(self.vectorstore.persist_dir)
        }


def main():
    """命令行主函数"""
    print("\n" + "=" * 60)
    print("  🤖 个人 RAG 知识库（省钱版）")
    print("  基于 DeepSeek + 本地 Embedding")
    print("=" * 60 + "\n")
    
    # 检查向量库是否存在
    if not Path('./chroma_db').exists():
        print("⚠️  向量库不存在，请先创建知识库\n")
        print("运行以下命令:")
        print("  python -m src.main --init\n")
        return
    
    # 初始化 RAG 系统
    logger.info("初始化 RAG 系统...")
    rag = RAGKnowledgeBase()
    
    # 显示统计
    stats = rag.get_stats()
    print(f"📊 知识库：{stats['documents']} 个文档 | {stats['chunks']} 个片段")
    print(f"💾 存储：{stats['vectorstore_path']}")
    print("\n" + "=" * 60)
    print("💬 开始对话（输入 q 退出）")
    print("=" * 60 + "\n")
    
    # 对话循环
    total_cost = 0.0
    total_queries = 0
    
    while True:
        try:
            question = input("你：").strip()
            
            if question.lower() in ['q', 'quit', 'exit']:
                print(f"\n👋 再见！")
                print(f"📊 本次会话：{total_queries} 次查询 | 花费：{total_cost:.4f}元")
                break
            
            if not question:
                continue
            
            # 特殊命令
            if question == '/stats':
                stats = rag.get_stats()
                print(f"\n📊 知识库统计:")
                print(f"  文档数：{stats['documents']}")
                print(f"  片段数：{stats['chunks']}")
                print(f"  总字符：{stats['total_chars']:,}")
                print()
                continue
            
            if question == '/rebuild':
                print("\n🔄 开始重建知识库...")
                rag.rebuild_knowledge_base()
                print("✓ 知识库重建完成\n")
                continue
            
            # 正常查询
            result = rag.query(question)
            print(f"\n🤖 {result['answer']}\n")
            
            if result['contexts']:
                print("📚 参考来源:")
                for i, ctx in enumerate(result['contexts'], 1):
                    print(f"  [{i}] {ctx['source']} (相似度：{ctx['score']:.2f})")
            
            print(f"⏱️  耗时：{result['duration']:.2f}秒 | 💰 成本：{result['cost']:.4f}元")
            print("-" * 60)
            
            total_cost += result['cost']
            total_queries += 1
            
        except KeyboardInterrupt:
            print(f"\n\n👋 再见！")
            break
        except Exception as e:
            logger.error(f"查询错误：{e}")
            print(f"\n❌ 错误：{e}\n")


if __name__ == '__main__':
    main()
