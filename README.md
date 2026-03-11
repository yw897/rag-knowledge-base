# 🤖 RAG 知识库系统

基于 DeepSeek + 本地 Embedding 的高性价比 RAG（检索增强生成）系统

## 💰 成本优势

| 方案 | 开发成本 | 月使用成本 | 推荐度 |
|------|----------|------------|--------|
| 通义千问 Max | ~30 元 | 130-550 元 | ⭐⭐⭐ |
| **DeepSeek + 本地 Embedding** | **~5 元** | **20-100 元** | ⭐⭐⭐⭐⭐ |

本系统采用 **DeepSeek-V3** + **本地 BGE-M3 Embedding**，实现极致性价比！

---

## 📁 项目结构

```
rag-knowledge-base/
├── src/                       # 源代码目录
│   ├── __init__.py
│   ├── chunk_strategy.py      # Chunk 策略（文档加载 + 文本切分）
│   ├── vector_store.py        # 向量数据库管理
│   ├── retriever.py           # 检索器（带缓存）
│   ├── generator.py           # 答案生成（LLM 调用）
│   ├── permission_control.py  # 权限控制
│   └── main.py                # 主入口
├── tests/                     # 测试目录
├── configs/                   # 配置文件目录
├── docs/                      # 文档文件夹（放入你的 PDF/TXT）
├── chroma_db/                 # 向量数据库（自动生成）
├── logs/                      # 日志文件夹
├── .env                       # API 密钥配置
├── requirements.txt           # Python 依赖
└── README.md                  # 项目说明
```

---

## 🚀 快速开始

### 步骤 1：安装依赖

```bash
# 进入项目目录
cd rag-knowledge-base

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 国内加速（可选）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 步骤 2：配置 API 密钥

创建 `.env` 文件：

```bash
# DeepSeek API 密钥（获取：https://platform.deepseek.com）
DEEPSEEK_API_KEY=sk-your-key-here

# 模型选择（省钱用 deepseek-chat，效果好用 deepseek-coder）
LLM_MODEL=deepseek-chat

# Embedding 模型（本地，免费）
EMBEDDING_MODEL=BAAI/bge-m3

# 日志级别
LOG_LEVEL=INFO
```

### 步骤 3：准备文档

将你的 PDF、Word、TXT 文档放入 `docs/` 文件夹：

```bash
# 示例
cp /path/to/your/document.pdf ./docs/
```

### 步骤 4：创建知识库

```bash
python -m src.main --init
```

或在 Python 中：

```python
from src.main import RAGKnowledgeBase

rag = RAGKnowledgeBase()
rag.create_knowledge_base('./docs')
```

### 步骤 5：开始查询

```bash
# 命令行模式
python -m src.main

# 或在 Python 中使用
python
>>> from src.main import RAGKnowledgeBase
>>> rag = RAGKnowledgeBase()
>>> result = rag.query("你的问题")
>>> print(result['answer'])
```

---

## 📦 核心模块说明

### 1. chunk_strategy.py（Chunk 策略）

**功能：** 文档加载和文本切分

- 支持 PDF、Word、TXT 格式
- 智能文本分块（可配置 chunk_size 和 overlap）
- 文档来源追踪

**使用示例：**

```python
from src.chunk_strategy import DocumentLoader, ChunkStrategy

loader = DocumentLoader('./docs')
docs = loader.load_all()

strategy = ChunkStrategy(chunk_size=600, chunk_overlap=100)
chunks = strategy.split_documents(docs)
```

### 2. vector_store.py（向量数据库）

**功能：** 向量存储和检索

- 使用 Chroma 本地向量数据库
- 集成 BGE-M3 本地 Embedding 模型（免费）
- 支持增量更新和重建

**使用示例：**

```python
from src.vector_store import VectorStoreManager

manager = VectorStoreManager(persist_dir='./chroma_db')
manager.create('./docs')  # 创建知识库

results = manager.search("查询内容", top_k=3)
```

### 3. retriever.py（检索器）

**功能：** 智能检索

- 相似度检索
- TTL 缓存（1 小时）
- 结果格式化

**使用示例：**

```python
from src.retriever import Retriever

retriever = Retriever(vectorstore_manager, top_k=3)
results = retriever.search("你的问题")
```

### 4. generator.py（答案生成）

**功能：** LLM 调用和回答生成

- 支持 DeepSeek API
- 自动重试机制
- 成本计算

**使用示例：**

```python
from src.generator import Generator, LLMClient

llm = LLMClient(model="deepseek-chat")
generator = Generator(llm)
result = generator.generate("问题", contexts)
```

### 5. permission_control.py（权限控制）

**功能：** 用户权限管理

- 多级权限（READ/WRITE/ADMIN/OWNER）
- 文档级访问控制
- 用户和文档管理

**使用示例：**

```python
from src.permission_control import PermissionController, PermissionLevel

controller = PermissionController()
controller.create_user("user1", "张三", PermissionLevel.READ)
controller.register_document("doc1", "test.pdf", "admin", is_public=True)
controller.share_document("doc1", "user1")
```

### 6. main.py（主入口）

**功能：** 系统集成

- 完整 RAG 流程
- 命令行交互
- 统计信息

---

## 💡 使用技巧

### 1. 优化检索质量

```python
# 增加检索数量
rag = RAGKnowledgeBase(top_k=5)

# 调整 chunk 大小
manager = VectorStoreManager(chunk_size=800, chunk_overlap=150)
```

### 2. 节省成本

- 使用本地 Embedding（完全免费）
- 缓存常见问题
- 合理设置 top_k（默认 3 即可）
- 使用 deepseek-chat 模型（更便宜）

### 3. 性能优化

```python
# 清除缓存
retriever.clear_cache()

# 重建知识库（增量更新）
rag.rebuild_knowledge_base('./docs')
```

---

## 🧪 测试

```bash
# 运行测试
python -m unittest discover tests/

# 或单独测试模块
python -m src.chunk_strategy
python -m src.vector_store
```

---

## 📊 成本估算

| 使用强度 | 日查询 | 月成本 |
|----------|--------|--------|
| 个人轻度 | 10 次 | ~20 元 |
| 个人中度 | 50 次 | ~80 元 |
| 团队重度 | 200 次 | ~300 元 |

**省钱技巧：**
1. ✅ 本地 Embedding 完全免费
2. ✅ 缓存常见问题
3. ✅ 合理设置 top_k
4. ✅ 使用 deepseek-chat 模型

---

## 🔧 常见问题

### Q1: 首次运行很慢？
**A:** 首次会下载 BGE-M3 模型（约 1GB），请耐心等待。后续会使用缓存。

### Q2: 如何获取 DeepSeek API 密钥？
**A:** 访问 https://platform.deepseek.com 注册并获取。

### Q3: 支持哪些文档格式？
**A:** 目前支持 PDF、Word (.docx)、TXT。其他格式可扩展 `chunk_strategy.py`。

### Q4: 如何更新知识库？
**A:** 将新文档放入 `docs/` 文件夹，运行 `rag.rebuild_knowledge_base()`。

---

## 📅 优化路线图

### 第 1 周：稳定性优化
- [ ] 增量更新（检测新增文档）
- [ ] 对话历史持久化
- [ ] 错误重试机制
- [ ] 健康检查

### 第 2 周：性能优化
- [ ] 检索缓存优化
- [ ] 批量向量化
- [ ] 混合检索（BM25 + 向量）
- [ ] 性能监控

### 第 3 周：功能扩展
- [ ] 多轮对话
- [ ] 问题改写
- [ ] 文档管理界面
- [ ] 导出功能

### 第 4 周：部署与生产化
- [ ] Docker 容器化
- [ ] 用户认证
- [ ] 监控告警
- [ ] 备份策略

---

## 📝 License

MIT License

---

## 👥 作者

青青 (Wendy 的数字半身)

**技术栈：**
- 大模型：DeepSeek-V3
- Embedding: BGE-M3（本地免费）
- 向量库：Chroma
- 框架：LangChain

**最后更新：** 2026-03-11
