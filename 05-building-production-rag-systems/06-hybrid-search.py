import warnings

warnings.filterwarnings("ignore")

import os
from dotenv import load_dotenv
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import Pinecone

load_dotenv()

INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "production-rag")
NAMESPACE = "topic-05"

embeddings = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)
pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

dense_store = PineconeVectorStore(
    index=pc.Index(INDEX_NAME),
    namespace=NAMESPACE,
    embedding=embeddings,
)

docs = [
    Document(
        page_content="ERR_CONN_8421 means the database connection pool is exhausted.",
        metadata={"source": "errors.md", "id": "err-8421"},
    ),
    Document(
        page_content="Database connectivity failures can be caused by network or credential problems.",
        metadata={"source": "db-guide.md", "id": "db-guide"},
    ),
    Document(
        page_content="The API gateway returns HTTP 429 when rate limits are exceeded.",
        metadata={"source": "api-guide.md", "id": "rate-limit"},
    ),
]

dense_store.add_documents(docs, ids=[d.metadata["id"] for d in docs])

bm25 = BM25Retriever.from_documents(docs)
bm25.k = 5


def reciprocal_rank_fusion(result_lists, constant=60):
    documents = {}
    scores = {}
    for result_list in result_lists:
        for rank, doc in enumerate(result_list, start=1):
            doc_id = doc.metadata["id"]
            documents[doc_id] = doc
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (constant + rank)
    ranked_ids = sorted(scores, key=scores.get, reverse=True)
    return [(documents[doc_id], scores[doc_id]) for doc_id in ranked_ids]


query = "what does ERR_CONN_8421 means?"

dense_results = dense_store.similarity_search(query, k=5)
sparse_results = bm25.invoke(query)
hybrid_results = reciprocal_rank_fusion([dense_results, sparse_results])

for doc, score in hybrid_results:
    print(f"\nscore:{round(score,5)} source:{doc.metadata["source"]}")
    print(f"content: {doc.page_content}")
