import os
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import Pinecone

load_dotenv()

class QueryPlan(BaseModel):
    rewritten_query: str = Field(description="clear standalone search query")
    expansions: list[str] = Field(description="related search queries")
    subquestions: list[str] = Field(description="atomic questions")

llm = ChatGroq(
    model= os.getenv("GROQ_MODEL","openai/gpt-oss-120b"),
    temperature=0
)

planner = llm.with_structured_output(QueryPlan)

embedding = PineconeEmbeddings(
    model = os.getenv("PINECONE_EMBED_MODEL","multilingual-e5-large")
)

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

store = PineconeVectorStore(
    index=pc.Index(os.getenv("PINECONE_INDEX_NAME","production-rag")),
    embedding=embedding,
    namespace="topic-02"
)

user_query="why is checkout slow and what changed last week?"

plan = planner.invoke(
    f"""Transform the user's question for enterprise document retrieval.
    
    User question: {user_query}
    
    Rules:
    - rewritten_query must be standalone.
    - expansions should add useful synonyms or alternate wording.
    - subquestions should split multi-part questions.
    - Keep the plan small and focused.
    """
)

print(plan.model_dump_json(indent=2))

queries = [plan.rewritten_query] + plan.expansions + plan.subquestions

seen = set()
retrieved = []

for query in queries:
    for doc in store.similarity_search(query,k=3):
        identity=(
            doc.metadata.get("source"),
            doc.metadata.get("page"),
            doc.page_content[:100],
        )
        if identity not in seen:
            seen.add(identity)
            retrieved.append(doc)

print(f"\nUnique chunks: {len(retrieved)}")
for doc in retrieved[:10]:
    print("\n",doc.metadata,"->",doc.page_content[:200])