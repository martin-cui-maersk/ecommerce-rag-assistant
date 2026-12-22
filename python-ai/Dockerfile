# python-ai 运行镜像：入库/检索脚本与后续 FastAPI 服务共用
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/root/.cache/huggingface

# libgomp1 是 torch CPU 版运行所需的 OpenMP 库
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 先装 CPU 版 torch，避免 pip 默认拉取带 CUDA 的 2GB+ 版本
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY . .

# 脚本里的 `from chunk import ...` 与 DOCS_DIR=../docs 都以 python-ai/ingest 为工作目录
WORKDIR /app/ingest

# 当前默认入口为入库脚本；Stage 6 接入 FastAPI 后改为 uvicorn 启动服务
CMD ["python", "embed_and_store.py"]
