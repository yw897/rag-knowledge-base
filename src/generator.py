"""
答案生成模块
调用大模型生成回答
"""

from openai import OpenAI
from dotenv import load_dotenv
from typing import Optional, Dict, List
import os
import logging
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

load_dotenv()


class LLMClient:
    """大模型客户端"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "deepseek-chat",
        base_url: str = "https://api.deepseek.com"
    ):
        """
        初始化 LLM 客户端
        
        Args:
            api_key: API 密钥
            model: 模型名称
            base_url: API 基础 URL
        """
        self.api_key = api_key or os.getenv('DEEPSEEK_API_KEY')
        self.model = model
        self.base_url = base_url
        
        if not self.api_key:
            raise ValueError("❌ 未找到 API 密钥，请设置 DEEPSEEK_API_KEY 环境变量")
        
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        
        logger.info(f"✓ LLM 客户端初始化完成：{self.model}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    def chat(
        self,
        prompt: str,
        system_prompt: str = "你是一个专业的问答助手。",
        temperature: float = 0.7,
        max_tokens: int = 1024
    ) -> Dict:
        """
        调用大模型生成回答
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
            max_tokens: 最大 token 数
        
        Returns:
            包含回答和用量的字典
        """
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        usage = response.usage
        answer = response.choices[0].message.content
        
        # 计算成本（DeepSeek 价格）
        input_cost = usage.prompt_tokens * 0.00000027  # 0.27 元/百万 token
        output_cost = usage.completion_tokens * 0.00000108  # 1.08 元/百万 token
        
        return {
            'answer': answer,
            'prompt_tokens': usage.prompt_tokens,
            'completion_tokens': usage.completion_tokens,
            'total_tokens': usage.total_tokens,
            'cost': input_cost + output_cost
        }
    
    def estimate_cost(self, text: str) -> float:
        """估算文本的 API 成本"""
        # 粗略估算：1 个汉字 ≈ 1.5 token
        tokens = len(text) * 1.5
        return tokens * 0.00000027


class Generator:
    """答案生成器"""
    
    def __init__(self, llm_client: LLMClient):
        """
        初始化生成器
        
        Args:
            llm_client: LLM 客户端
        """
        self.llm = llm_client
    
    def generate(
        self,
        question: str,
        contexts: List[Dict],
        system_prompt: Optional[str] = None
    ) -> Dict:
        """
        基于上下文生成回答
        
        Args:
            question: 用户问题
            contexts: 检索到的上下文
            system_prompt: 系统提示（可选）
        
        Returns:
            生成结果
        """
        if not contexts:
            return {
                'answer': "抱歉，知识库为空或未找到相关信息。请先添加文档并创建知识库。",
                'contexts': [],
                'cost': 0,
                'tokens': 0
            }
        
        # 构建上下文文本
        context_text = self._format_contexts(contexts)
        
        # 构建 Prompt
        prompt = self._build_prompt(question, context_text)
        
        # 调用 LLM
        if system_prompt is None:
            system_prompt = "你是一个专业的问答助手。请根据上下文信息回答问题。"
        
        result = self.llm.chat(prompt, system_prompt=system_prompt)
        
        return {
            'answer': result['answer'],
            'contexts': contexts,
            'cost': result['cost'],
            'tokens': result['total_tokens']
        }
    
    def _format_contexts(self, contexts: List[Dict]) -> str:
        """格式化上下文"""
        text = ""
        for i, ctx in enumerate(contexts, 1):
            text += f"[{i}] 来源：{ctx['source']} (相似度：{ctx['score']:.2f})\n"
            text += f"{ctx['content']}\n\n"
        return text
    
    def _build_prompt(self, question: str, context: str) -> str:
        """构建最终 Prompt"""
        return f"""你是一个专业的问答助手。请根据以下上下文信息回答问题。

要求：
1. 基于上下文回答，不要编造信息
2. 如果上下文没有答案，如实告知
3. 回答要简洁清晰
4. 注明信息来源

上下文信息：
{context}

问题：{question}

请回答："""


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    
    llm = LLMClient()
    generator = Generator(llm)
    result = generator.generate("你好，请介绍一下自己", [])
    
    print(f"回答：{result['answer']}")
    print(f"Token 用量：{result['tokens']}")
    print(f"成本：{result['cost']:.6f}元")
