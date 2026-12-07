import os
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "production-rag")

embeddings = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)
pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
dimension = len(embeddings.embed_query("dimension probe"))

if not pc.has_index(INDEX_NAME):
    pc.create_index(
        name=INDEX_NAME,
        dimension=dimension,
        metric="cosine",
        spec=ServerlessSpec(
            cloud=os.getenv("PINECONE_CLOUD", "aws"),
            region=os.getenv("PINECONE_REGION", "us-east-1"),
        ),
    )

index = pc.Index(INDEX_NAME)


def tenant_store(tenant_id: str) -> PineconeVectorStore:
    return PineconeVectorStore(
        index=index,
        embedding=embeddings,
        namespace=f"tenant-{tenant_id}",
    )


acme = tenant_store("acme")
globex = tenant_store("globex")

acme.add_documents(
    [
        Document(
            page_content="Acme support SLA is 2 hours.",
            metadata={
                "document_id": "sla-001",
                "source": "sla.md",
                "department": "support",
                "version": 1,
            },
        )
    ],
    ids=["sla-001-v1"],
)

globex.add_documents(
    [
        Document(
            page_content="Globex support SLA is 8 hours.",
            metadata={
                "document_id": "sla-001",
                "source": "sla.md",
                "department": "support",
                "version": 1,
            },
        )
    ],
    ids=["sla-001-v1"],
)

print("ACME:", acme.similarity_search("What is our SLA?", k=1)[0].page_content)
print("GLOBEX:", globex.similarity_search("What is our SLA?", k=1)[0].page_content)
