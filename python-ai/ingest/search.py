import os
import argparse
from dotenv import load_dotenv
import psycopg2
from pgvector.psycopg2 import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()

DB_DSN = os.getenv("DB_DSN")
MODEL_NAME = os.getenv("EMBED_MODEL")

def search(query: str, top_k: int = 5):
    model = SentenceTransformer(MODEL_NAME)
    q_emb = model.encode([query], normalize_embeddings=True)[0]

    conn = psycopg2.connect(DB_DSN)
    register_vector(conn)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT content, source, section, doc_type,
               1 - (embedding <=> %s) AS similarity
        FROM chunks
        ORDER BY embedding <=> %s
        LIMIT %s;
        """,
        (q_emb, q_emb, top_k),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", required=True)
    parser.add_argument("--topk", type=int, default=5)
    args = parser.parse_args()

    rows = search(args.query, args.topk)
    for i, (content, source, section, doc_type, sim) in enumerate(rows, 1):
        print(f"\n--- Top {i} | sim={sim:.4f} | {doc_type} | {source} | {section} ---")
        print(content[:300])

if __name__ == "__main__":
    main()