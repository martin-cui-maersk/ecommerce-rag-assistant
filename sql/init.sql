-- 本项目数据库初始化脚本
-- 由 docker-entrypoint-initdb.d 在数据卷为空时自动执行一次（仅首次创建容器时生效）

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS chunks (
    id             BIGSERIAL PRIMARY KEY,
    content        TEXT        NOT NULL,
    embedding      VECTOR(768),
    source         VARCHAR(255),
    section        VARCHAR(255),
    doc_type       VARCHAR(64),
    effective_date DATE,
    permission     VARCHAR(64) NOT NULL DEFAULT 'public',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 关于向量索引：
-- 当前语料只有 32 条 chunk，顺序扫描（精确检索）既准确又足够快，所以这里不建索引。
-- 数据量上来后（Stage 4）再二选一，建在 embedding 列上：
--   1) HNSW（推荐，随时可建、无需调参）：
--      CREATE INDEX idx_chunks_embedding_hnsw ON chunks USING hnsw (embedding vector_cosine_ops);
--   2) IVFFlat（需在数据写入之后建，并配合调整 lists / ivfflat.probes）：
--      CREATE INDEX idx_chunks_embedding_ivf ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 4);
