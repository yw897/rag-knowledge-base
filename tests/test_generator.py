"""
Generator 模块单元测试
"""

import unittest
from unittest.mock import Mock, patch
import sys
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from generator import LLMClient, Generator


class TestLLMClient(unittest.TestCase):
    """LLMClient 测试"""
    
    def test_init_with_api_key(self):
        """测试初始化 LLM 客户端"""
        with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test-key'}):
            client = LLMClient(api_key='test-key')
            self.assertEqual(client.model, 'deepseek-chat')
            self.assertEqual(client.base_url, 'https://api.deepseek.com')
    
    def test_init_without_api_key(self):
        """测试缺少 API 密钥时抛出异常"""
        with patch.dict('os.environ', {}, clear=True):
            with self.assertRaises(ValueError):
                LLMClient()
    
    def test_estimate_cost(self):
        """测试成本估算"""
        with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test-key'}):
            client = LLMClient()
            cost = client.estimate_cost("你好")
            self.assertGreater(cost, 0)


class TestGenerator(unittest.TestCase):
    """Generator 测试"""
    
    def setUp(self):
        """设置测试夹具"""
        with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test-key'}):
            self.llm = LLMClient()
            self.generator = Generator(self.llm)
    
    def test_generate_with_empty_contexts(self):
        """测试空上下文生成"""
        result = self.generator.generate("你好", [])
        self.assertIn("抱歉", result['answer'])
        self.assertEqual(result['cost'], 0)
    
    def test_format_contexts(self):
        """测试上下文格式化"""
        contexts = [
            {'source': 'doc1.pdf', 'score': 0.95, 'content': '内容 1'},
            {'source': 'doc2.pdf', 'score': 0.85, 'content': '内容 2'}
        ]
        formatted = self.generator._format_contexts(contexts)
        self.assertIn('doc1.pdf', formatted)
        self.assertIn('内容 1', formatted)
        self.assertIn('0.95', formatted)


if __name__ == '__main__':
    unittest.main()
