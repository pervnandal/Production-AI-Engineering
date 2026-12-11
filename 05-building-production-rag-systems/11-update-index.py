import hashlib
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone

load_dotenv()

INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "production-rag")
NAMESPACE = "topic-12"
DOCUMENT_ID = "employee-handbook"

OLD_TEXT = """
Employee Handbook
Leave Policy:
Employees receive 20 paid leave days per year.
"""

NEW_TEXT = """
Employee Handbook
Leave Policy:
Employees receive 25 paid leave days per year.
"""


def checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def chunk_document(text: str, version: str):
    splitter = RecursiveCharacterTextSplitter(chunk_size=250, chunk_overlap=30)
    chunks = splitter.create_documents([text])

    ids = []
    for i, chunk in enumerate(chunks):
        chunk.metadata.update(
            {
                "document_id": DOCUMENT_ID,
                "version": version,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        ids.append(f"{DOCUMENT_ID}:{version}:{i}")
    return chunks, ids


embeddings = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)
pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

store = PineconeVectorStore(
    index=pc.Index(INDEX_NAME),
    embedding=embeddings,
    namespace=NAMESPACE,
)

v1 = checksum(OLD_TEXT)
chunks_v1, ids_v1 = chunk_document(OLD_TEXT, v1)
store.add_documents(chunks_v1, ids=ids_v1)

print("Before update:")
for doc in store.similarity_search("How many leave days?", k=3):
    print(doc.metadata, doc.page_content)

v2 = checksum(NEW_TEXT)
chunks_v2, ids_v2 = chunk_document(NEW_TEXT, v2)
store.add_documents(chunks_v2, ids=ids_v2)
store.delete(ids=ids_v1)

print("\nAfter update:")
for doc in store.similarity_search("How many leave days?", k=3):
    print(doc.metadata, doc.page_content)
