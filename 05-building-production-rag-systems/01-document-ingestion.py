import hashlib
import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_core.documents import Document
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

BASEDIR = Path(__file__).resolve().parent
DATA_DIR = BASEDIR / "data"
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "production-rag")
# a namespace is a logical partition inside a single index
# that separates vectors into isolated groups.
NAMESPACE = "topic-02"


def load_file(path: Path) -> list[Document]:
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        docs = PyPDFLoader(str(path)).load()
    elif suffix in (".txt", ".md"):
        docs = TextLoader(str(path), encoding="utf-8").load()
    else:
        return []

    for doc in docs:
        doc.metadata["source"] = path.name
        doc.metadata["source_path"] = str(path.resolve())
        doc.metadata["file_type"] = suffix.lstrip(".")
    return docs


def stable_chunk_id(doc: Document, position: int) -> str:
    raw = f"{doc.metadata.get("source_path")}|{position}|{doc.page_content}"
    return hashlib.sha256(raw.encode(encoding="utf-8")).hexdigest()


def main():
    DATA_DIR.mkdir(exist_ok=True)

    # Loading Documents
    documents = []
    for path in DATA_DIR.rglob("*"):
        if path.is_file():
            documents.extend(load_file(path))

    if not documents:
        print(f"add pdf/txt/md file to: {DATA_DIR}")
        return

    # Text Splitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000, chunk_overlap=150, add_start_index=True
    )

    # Chunking
    chunks = splitter.split_documents(documents)

    # Pinecone
    embeddings = PineconeEmbeddings(
        model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
    )
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    dimensions = len(embeddings.embed_query("dimesion probe"))

    # Creating Index
    if not pc.has_index(INDEX_NAME):
        pc.create_index(
            name=INDEX_NAME,
            dimension=dimensions,
            metric="cosine",
            spec=ServerlessSpec(
                cloud=os.getenv("PINECONE_CLOUD", "aws"),
                region=os.getenv("PINECONE_REGION", "us-east-1"),
            ),
        )
    store = PineconeVectorStore(
        index=pc.Index(INDEX_NAME), embedding=embeddings, namespace=NAMESPACE
    )

    ids = []
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = i
        ids.append(stable_chunk_id(chunk, i))

    batch_size = 64
    for start in range(0, len(chunks), batch_size):
        end = start + batch_size
        store.add_documents(chunks[start:end], ids=ids[start:end])
        print(f"Indexed {min(end, len(chunks))}/{len(chunks)} chunks")

    print("Ingestion Completed")


if __name__ == "__main__":
    main()
