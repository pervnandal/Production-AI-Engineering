## mem0 can be used for memory

import os
import psycopg
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

CONNINFO = (
    f"host={os.getenv('POSTGRES_HOST')} "
    f"port={os.getenv('POSTGRES_PORT','5432')} "
    f"dbname={os.getenv('POSTGRES_DB')} "
    f"user={os.getenv('POSTGRES_USER')} "
    f"password={os.getenv('POSTGRES_PASSWORD')} "
    f"sslmode=require"
)


def vec(x):
    return "[" + ",".join(str(float(v)) for v in x) + "]"


with psycopg.connect(CONNINFO) as conn:
    with conn.cursor() as cur:
        cur.execute("""CREATE EXTENSION IF NOT EXISTS vector;""")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS demo_memories(
                id SERIAL PRIMARY KEY,
                user_id TEXT NOT NULL,
                content TEXT NOT NULL,
                embedding VECTOR(384) NOT NULL
            )
        """)

        text = "the user prefers python for backend APIs"

        emb = vec(embedder.encode(text, normalize_embeddings=True))

        cur.execute(
            """
            INSERT INTO demo_memories(
                user_id,content,embedding
            ) values (%s,%s,%s::vector)
            """,
            ("user_101", text, emb),
        )

# Search Memory
query = "whichj language do i prefer for backend APIs?"
q = vec(embedder.encode(text, normalize_embeddings=True))

with psycopg.connect(CONNINFO) as conn:
    with conn.cursor() as cur:
        cur.execute(
            """
                    SELECT
                        content,
                        1-(embedding <=> %s::vector) AS similarity
                    FROM demo_memories
                    WHERE user_id=%s
                    ORDER BY embedding <=> %s::vector
                    LIMIT 3
                """,
            (q, "user_101", q),
        )

        results = cur.fetchall()
        print(results)
