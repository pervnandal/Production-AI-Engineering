import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import Pinecone

load_dotenv()


class Citation(BaseModel):
    source_id: str
    source: str
    page: float | None = None


class GroundedAnswer(BaseModel):
    answer: str = Field(description="Answer with [S1], [S2] citations")
    citations: list[Citation]


embeddings = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)
pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

store = PineconeVectorStore(
    index=pc.Index(os.getenv("PINECONE_INDEX_NAME", "production-rag")),
    embedding=embeddings,
    namespace="topic-02",
)

query = "What is rainfall measurement?"
docs = store.similarity_search(query, k=5)

source_map = {}
blocks = []

for i, doc in enumerate(docs, 1):
    sid = f"S{i}"
    source_map[sid] = {
        "source": doc.metadata.get("source", "unknown"),
        "page": doc.metadata.get("page"),
    }
    blocks.append(
        f"[{sid}]\nsource={source_map[sid]["source"]}\n"
        f"page={source_map[sid]["page"]}\n{doc.page_content}",
    )

llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
    temperature=0,
)

structure_llm = llm.with_structured_output(GroundedAnswer)

result = structure_llm.invoke(f"""You are a grounded enterprise assistant.
    
    Rules:
    1. Answer only from sources below.
    2. Every factual claim must include a source marker like [S1].
    3. Never invent source IDs.
    4. If sources are insufficient, say so.
    
    Sources: {chr(10).join(blocks)}
    
    Question: {query}
    """)

validated = []
for citation in result.citations:
    if citation.source_id in source_map:
        expected = source_map[citation.source_id]
        citation.source = expected["source"]
        citation.page = expected["page"]
        validated.append(citation)

result.citations = validated
print(result.model_dump_json(indent=2))
