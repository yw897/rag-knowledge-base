# RAG 知识库系统 Dockerfile
# 基于 Python 3.10

FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY src/ ./src/
COPY configs/ ./configs/

# 创建日志和数据目录
RUN mkdir -p logs chroma_db docs

# 设置权限
RUN chmod +x src/main.py

# 暴露端口（如果需要 Web 界面）
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.path.insert(0, 'src'); from main import RAGKnowledgeBase; print('OK')" || exit 1

# 默认命令
CMD ["python", "-m", "src.main"]

# 开发模式（可选）
# docker build -t rag-knowledge-base .
# docker run -it --rm -v $(pwd)/docs:/app/docs -v $(pwd)/chroma_db:/app/chroma_db rag-knowledge-base
