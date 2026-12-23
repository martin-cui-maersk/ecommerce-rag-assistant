# ecommerce-rag-assistant

一个用于学习 RAG（检索增强生成）的电商智能客服项目：把售后制度、FAQ、商品手册等文档接入知识库，回答用户关于退款、换货、物流、促销和订单的问题。

项目按阶段推进，每个阶段有明确的产出和验收标准，见[学习计划](#学习计划)。

## 技术栈

| 层 | 选型 | 状态 |
|---|---|---|
| 文档切分与向量化 | Python + sentence-transformers（`BAAI/bge-base-zh-v1.5`，768 维） | 已使用 |
| 向量存储与检索 | PostgreSQL + pgvector（`pgvector/pgvector:pg17`，容器 `rag-postgres`，库 `ecommerce_rag`，端口 15432） | 已使用 |
| 生成层 | 本地 LLM：Ollama 容器（`rag-ollama`，端口 11434，OpenAI 兼容接口，默认模型 `qwen2.5:3b`） | 已使用 |
| 服务化 | FastAPI + Redis（容器 `rag-redis`，端口 16379）+ PHP 网关 | 计划中 |

## 目录结构

```text
.
├── python-ai/                 # Python AI 侧
│   ├── docs/                  # 语料：制度文档（Markdown）+ 订单快照（CSV）
│   ├── ingest/
│   │   ├── chunk.py           # 按二级标题切分 Markdown，抽取元数据（跳过“前言”块）
│   │   ├── embed_and_store.py # 向量化并写入 pgvector（TRUNCATE 后重建）
│   │   ├── search.py          # 余弦相似度检索（CLI）
│   │   ├── ai_client.py       # 阈值过滤 + 编号 context + 调 LLM（OpenAI 兼容接口）
│   │   ├── answer.py          # 端到端问答 CLI：answer.py --query "..."
│   │   └── parse.py           # 预留：结构化数据解析（未实现）
│   ├── Dockerfile             # python-ai 镜像（CPU 版 torch + 依赖 + 代码）
│   ├── .dockerignore
│   └── requirements.txt
├── sql/
│   └── init.sql               # 建库初始化：vector 扩展 + chunks 表（首次启动自动执行）
├── php-gateway/               # PHP 网关（待建）
├── docker-compose.yml         # 项目专用编排：postgres + redis + python-ai
├── .env.example               # 环境变量模板（复制为 .env 使用）
└── .env                       # 本地环境变量（不入库）
```

## 当前进度

- [x] Stage 0 语料与环境
- [x] Stage 1 最小检索链路（32 条 chunk，768 维，余弦检索）
- [x] Stage 2 端到端问答（26 条 chunk，阈值 0.5，带引用回答）
- [ ] **Stage 3 评测体系 ← 当前阶段**
- [ ] Stage 4 检索增强
- [ ] Stage 5 结构化数据与工具调用
- [ ] Stage 6 服务化与工程化

## 快速开始

所有基础设施都在项目自己的 compose 里，与宿主机上的 `docker-lnmp` 互不影响（本项目 pgvector 用 15432，redis 用 16379 以避开其占用的 6379）。首次使用先把 `.env.example` 复制为 `.env`。

### 方式一：docker compose（推荐）

```bash
# 1. 启动 postgres + redis + ollama；首次启动会自动执行 sql/init.sql 建表
docker compose up -d

# 2. 拉取 LLM 模型（首次约 1.9GB，存入 ollama_data 数据卷）
docker compose exec ollama ollama pull qwen2.5:3b

# 3. 入库：切分 -> 向量化 -> 写入 chunks（会清空重建）
docker compose run --rm python-ai python embed_and_store.py

# 4. 检索
docker compose run --rm python-ai python search.py --query "退款审核通过后多久到账" --topk 3

# 5. 端到端问答（检索 + 本地 LLM + 引用）
docker compose run --rm python-ai python answer.py --query "退款审核通过后多久到账"

# 6. 测试本地 LLM（OpenAI 兼容接口）
curl http://localhost:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen2.5:3b","messages":[{"role":"user","content":"用一句话解释什么是RAG"}]}'
```

- `python-ai` 声明在 `app` profile 中，默认 `docker compose up -d` 不会启动它；执行脚本时用 `docker compose run --rm python-ai ...` 临时拉起（显式指定服务名时不受 profile 限制）。
- 首次执行会把 bge 模型下载到 `hf_cache` 数据卷（走 `HF_ENDPOINT`，默认 `https://huggingface.co`；国内网络可在 `.env` 改为 `https://hf-mirror.com`），之后复用。
- 改了代码或依赖需要重建镜像时，在 `run` 上加 `--build`：`docker compose run --rm --build python-ai ...`。
- 数据卷 `postgres_data` 非空时 `sql/init.sql` 不会重复执行；改了建表脚本需要 `docker compose down -v` 后重新 `up -d`（会清空数据，需重新入库）。
- 关于本地 LLM：macOS 的 Docker Desktop 不支持 GPU 直通，`rag-ollama` 容器内是 CPU 推理，3B 级模型够用但不算快；想要 Metal 加速可改用本机原生 Ollama（接口同为 `http://localhost:11434/v1`，需先停掉容器避免端口冲突）。换模型只需 `docker compose exec ollama ollama pull <模型名>` 并修改 `.env` 的 `LLM_MODEL`。

### 方式二：本地 venv（开发调试）

```bash
cd python-ai/ingest
../../.venv/bin/python embed_and_store.py
../../.venv/bin/python search.py --query "退款审核通过后多久到账" --topk 3
../../.venv/bin/python answer.py --query "退款审核通过后多久到账"
```

### 环境变量（`.env`）

| 变量 | 说明 | 当前值 |
|---|---|---|
| `DB_DSN` | 宿主机脚本连接串 | `postgresql://rag:***@localhost:15432/ecommerce_rag` |
| `DOCS_DIR` | 语料目录（相对 `python-ai/ingest`） | `../docs` |
| `EMBED_MODEL` | Embedding 模型 | `BAAI/bge-base-zh-v1.5` |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | compose 中数据库的库名、账号、密码 | `ecommerce_rag` / `rag` / `ragpass` |
| `POSTGRES_HOST_PORT` / `REDIS_HOST_PORT` | 映射到宿主机的端口 | `15432` / `16379` |
| `TZ` | 时区 | `Asia/Shanghai` |
| `HF_ENDPOINT` | 容器内下载模型的 HuggingFace 地址 | `https://huggingface.co`（国内可改 `https://hf-mirror.com`） |
| `LLM_MODEL` | Ollama 中使用的生成模型 | `qwen2.5:3b` |
| `LLM_BASE_URL` | 宿主机脚本访问 LLM 的 OpenAI 兼容地址 | `http://localhost:11434/v1` |
| `LLM_API_KEY` | OpenAI 兼容接口的占位密钥（Ollama 不校验） | `ollama` |
| `OLLAMA_HOST_PORT` / `OLLAMA_KEEP_ALIVE` | Ollama 宿主机端口 / 模型内存驻留时长 | `11434` / `30m` |

> 注意：`DOCS_DIR` 依赖当前工作目录，脚本需在 `python-ai/ingest` 下运行。容器内的 `DB_DSN`、`LLM_BASE_URL` 由 compose 覆盖为 `postgres:5432`、`http://ollama:11434/v1`，与宿主机脚本用的 localhost 地址互不干扰。

## 语料说明

`python-ai/docs/` 下的文档是特意设计的，覆盖 RAG 的常见考点：

| 文件 | 内容 | 考点 |
|---|---|---|
| `refund_policy.md` | 退款制度 | 单跳事实、条款级引用 |
| `after_sale_policy.md` | 售后与换货制度 | 与退款制度区分（换货 ≠ 退款） |
| `shipping_policy.md` | 物流政策 | 多条件事实（承运商 / 时效） |
| `promo_rules.md` | 促销规则 | 生效日期 2026-12-01、活动有效期至 2026-12-31 → 时效判断 |
| `faq.md` | 常见问题 | 与制度条款重复 → 去重 / 多源一致 |
| `product_manual_sku001.md` | 商品参数手册 | 结构化参数（SKU001 / SKU002） |
| `order_snapshots.csv` | 订单快照（6 条） | 结构化数据，不应走向量检索 → SQL / 工具调用 + 权限隔离 |

## 学习计划

### 原则

1. 一次只推进一个阶段，验收通过再进入下一阶段。
2. 先有基线再优化：Stage 3 跑出评测数字之前，不动检索策略。
3. 每个阶段结束用 git 提交一次，提交信息写清阶段编号。
4. 记录“为什么这么选”，而不只是“写了什么”。

### Stage 0 语料与环境（已完成）

- 准备 6 篇制度/手册类 Markdown 和 1 份订单 CSV，覆盖重复、时效、结构化等考点。
- 启动 pgvector 容器，确定 embedding 模型为 `bge-base-zh-v1.5`（768 维）。
- **验收**：文档齐备，数据库可连接。

### Stage 1 最小检索链路（已完成）

- 产出：`chunk.py`（按 `##` 切分 + 元数据）、`embed_and_store.py`（归一化向量入库）、`search.py`（余弦检索 CLI）。
- 要点：`normalize_embeddings=True` + `<=>` 升序 + `1 - distance` 求余弦相似度；标题行保留在 chunk 内，便于引用。
- **验收**：32 条 chunk 入库，典型问题 top-3 能命中相关条款。
- 已知遗留：前言块、无阈值（已在 Stage 2 解决）；无 `permission` 过滤、CSV 未入库、chunk 无长度上限（后续阶段处理）。

### Stage 2 端到端问答（已完成）

目标：把检索接到 LLM 上，跑通“提问 → 检索 → 生成 → 带引用回答”。

生成层：本地 Ollama 容器 + `qwen2.5:3b`（OpenAI 兼容接口，`.env` 配置 `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY`）。

任务：

- [x] `chunk.py` 跳过“前言”块（仅含标题、生效日期、发布部门的块）→ 入库 26 条
- [x] 新增 `answer.py` + `ai_client.py`：检索 top-k → 阈值过滤 → 编号 context（`[i] (doc_type | source | section)`）→ 调 LLM → 输出答案 + 引用
- [x] 加相似度阈值 0.5：无 chunk 过阈值时直接回复“知识库中没有找到足够相关的资料。”，不调 LLM（域外问题 top5 相似度 ≤0.42，0.5 才能让兜底分支生效）
- [x] prompt 约束：只依据资料回答、资料不足说不知道；补充订单约束——资料只含通用政策，不含具体订单信息，涉及订单号/订单状态时明确说无法查询，不推断
- [x] 补 `sql/init.sql`，对齐 `docker-compose.yml` 与 `.env.example`

验收（全部通过）：

- “退款审核通过后多久到账” → 1-3 个工作日，引用 `[1] faq.md Q1`
- “你们卖手机壳吗” → 走阈值兜底，回复“知识库中没有找到足够相关的资料。”
- “订单 A12345 退款到哪一步了” → 明确说明无法查询订单，不根据政策推断（订单查询属于 Stage 5）
- 加测“换货审核需要多久” → 2 个工作日，引用 `[1] after_sale_policy.md 第4条`

已知遗留：多跳问题“满减订单退款优惠怎么退”答案正确但 top1 命中 FAQ Q6 而非 `promo_rules.md` 第3条（留待 Stage 4）；无 `permission` 过滤；CPU 推理下长回答较慢，请求超时 120s 在机器高负载时可能触发。

知识点：Prompt 组装、上下文窗口、引用溯源、拒答与幻觉边界。

### Stage 3 评测体系（当前阶段）

目标：把“感觉答得对”变成可度量的数字，作为后续优化的基线。

任务：

- [ ] 建 golden set 30-50 条：`{问题, 答案要点, 相关来源/章节, 类型}`，覆盖单跳、多跳、时效、域外、订单、重复内容
- [ ] 检索指标：Recall@k、MRR、nDCG
- [ ] 生成指标：faithfulness（是否忠于资料）、answer relevance（是否答到点上），可用 LLM-as-judge 或 RAGAS
- [ ] 一键评测脚本，输出每个问题得分与汇总

验收：能复现一份基线报告，后续每次改动都能对比涨跌。

知识点：检索评测 vs 生成评测、LLM-as-judge、评测集构造。

### Stage 4 检索增强

目标：针对 Stage 3 暴露的失败用例做定向优化。

任务：

- [ ] Query 侧加 BGE 指令前缀（`为这个句子生成表示以用于检索相关文章：`），passage 不加
- [ ] 元数据过滤：`doc_type`、`effective_date`、`permission`
- [ ] 混合检索：BM25（tsvector 或 rank_bm25）+ 向量，RRF 融合
- [ ] Rerank：`bge-reranker-base` 重排 top20 → top5
- [ ] 去重（FAQ 与制度条款重复）与邻接块拼接
- [ ] 长文档的 token 上限、切分与 overlap；调整 ivfflat `lists` / `probes` 或改用 HNSW

验收：Stage 3 的失败用例（如“满减订单退款优惠怎么算” top1 命中 `promo_rules.md` 第 3 条）修正，Recall@5 有提升。

知识点：混合检索、RRF、Cross-Encoder 重排、索引参数。

### Stage 5 结构化数据与工具调用

目标：让订单类问题走结构化查询，而不是向量检索。

任务：

- [ ] `order_snapshots.csv` 导入 `orders` 表，按 `user_id` 做权限隔离
- [ ] Function calling 路由：政策问题 → RAG；订单问题 → SQL 工具；组合问题（“A12345 退款何时到账”）先查状态再取条款
- [ ] 工具返回结果同样带来源，供答案引用

验收：订单类问题基于真实行数据回答，且查询不到他人的订单。

知识点：工具调用、Text-to-SQL、行级权限、混合问题拆解。

### Stage 6 服务化与工程化

目标：从脚本变成可运行的服务，工程上可复现。

任务：

- [ ] FastAPI `/chat` 接口（SSE 流式），模型常驻内存
- [ ] Redis 做会话与热点查询缓存（复用 compose 中的 redis）
- [ ] PHP 网关：鉴权、限流、转发（`php-gateway/`）
- [ ] 请求日志：query、召回 chunk id、相似度、耗时、token 用量
- [ ] pytest 单测 + README 启动说明 + 一键启动脚本

验收：一条命令起服务，完整跑通问答与评测。

知识点：服务化、缓存、可观测性、测试。
