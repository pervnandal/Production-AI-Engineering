import os
from langchain_core.documents import Document
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import ServerlessSpec, Pinecone
from dotenv import load_dotenv

load_dotenv()

INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "production-rag")
NAMESPACE = "topic-03"

embeddings = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)

query = "How many vacations do employees get?"
vector = embeddings.embed_query(query)
print(f"Embeddings dimension: {len(vector)}")
print(f"First 5 values {vector[:5]}")

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

if not pc.has_index(INDEX_NAME):
    pc.create_index(
        name=INDEX_NAME,
        dimension=len(vector),
        metric="cosine",
        spec=ServerlessSpec(
            cloud=os.getenv("PINECONE_CLOUD", "aws"),
            region=os.getenv("PINECONE_REGION", "us-east-1"),
        ),
    )

store = PineconeVectorStore(
    index=pc.Index(INDEX_NAME),
    namespace=NAMESPACE,
    embedding=embeddings,
)

docs = [
    Document(
        page_content="Full-time employees receive 20 paid leave days each year.",
        metadata={"source": "handbook.md", "section": "leave"},
    ),
    Document(
        page_content="Employees receive a yearly allowance for professional training.",
        metadata={"source": "handbook.md", "section": "learning"},
    ),
]

store.add_documents(
    documents=docs, 
    ids=["leave-policy-v1", "learning-policy-v1"]
)

result = store.similarity_search_with_score(query, k=2)

for doc, score in result:
    print(f"\nScore: {score}")
    print(f"Metadata: {doc.metadata}")
    print(f"Content: {doc.page_content}")