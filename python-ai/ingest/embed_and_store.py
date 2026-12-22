import os
from dotenv import load_dotenv
import psycopg2
from pgvector.psycopg2 import register_vector
from sentence_transformers import SentenceTransformer
from chunk import load_all_chunks

load_dotenv()

DB_DSN = os.getenv("DB_DSN")
DOCS_DIR = os.getenv("DOCS_DIR", "../docs")
MODEL_NAME = os.getenv("EMBED_MODEL")

def main():
    chunks = load_all_chunks(DOCS_DIR)
    print(f"loaded {len(chunks)} chunks")

    model = SentenceTransformer(MODEL_NAME)
    texts = [c["content"] for c in chunks]
    embeddings = model.encode(texts, normalize_embeddings=True, batch_size=32)
    print(f"encoded shape: {embeddings.shape}")

    conn = psycopg2.connect(DB_DSN)
    register_vector(conn)
    cur = conn.cursor()

    cur.execute("TRUNCATE chunks RESTART IDENTITY;")

    for c, emb in zip(chunks, embeddings):
        cur.execute(
            """
            INSERT INTO chunks (content, embedding, source, section, doc_type, effective_date, permission)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                c["content"],
                emb,
                c["source"],
                c["section"],
                c["doc_type"],
                c["effective_date"],
                c["permission"],
            ),
        )

    conn.commit()
    cur.close()
    conn.close()
    print("done")

if __name__ == "__main__":
    main()