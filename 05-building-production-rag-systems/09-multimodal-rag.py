import os
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import Pinecone

load_dotenv()

normalized_docs = [
    Document(
        page_content=(
            "TABLE: Q2 cloud cost by team. Platform: $120,000. "
            "Data: $82,000. AI: $145,000. "
            "The AI team has the highest Q2 cloud cost."
        ),
        metadata={
            "modality": "table",
            "source": "q2_costs.xlsx",
            "asset_ref": "q2-cost-table",
        },
    ),
    Document(
        page_content=(
            "CHART DESCRIPTION: Monthly API latency rose from roughly 180 ms "
            "in January to 410 ms in June. The sharpest increase was May to June."
        ),
        metadata={
            "modality": "chart",
            "source": "latency_report.png",
            "asset_ref": "latency-chart",
        },
    ),
    Document(
        page_content="TEXT: The engineering objective is to keep P95 API latency below 250 ms.",
        metadata={"modality": "text", "source": "slo.md", "asset_ref": "slo-text"},
    ),
]

embeddings = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)
pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

store = PineconeVectorStore(
    index=pc.Index(os.getenv("PINECONE_INDEX_NAME", "production-rag")),
    embedding=embeddings,
    namespace="topic-10",
)

store.add_documents(
    normalized_docs,
    ids=["q2-cost-table", "latency-chart", "slo-text"],
)

query = "Which team spent the most on cloud in Q2?"
docs = store.similarity_search(query, k=3)
context = "\n\n".join(
    f"[source={d.metadata["source"]}, modality={d.metadata['modality']}]\n{d.page_content}"
    for d in docs
)

llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
    temperature=0,
)

response = llm.invoke(f"""Answer only from the retrieved multimodal context.
    Cite the source filename.
    
    Context: {context}
    
    Question: {query}
    """)

print(response.content)
