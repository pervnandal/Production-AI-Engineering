import os
from dataclasses import dataclass
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import Pinecone

load_dotenv()

INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "production-rag")
NAMESPACE = "topic-04"

@dataclass
class User:
    id: str
    departement: str
    clearance: int

embeddings = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)
pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

store = PineconeVectorStore(
    index=pc.Index(INDEX_NAME),
    namespace=NAMESPACE,
    embedding=embeddings,
)

store.add_documents(
    [
        Document(
            page_content="All employees can expense up to $50 for home internet.",
            metadata={"source": "benefits.md", "department": "all", "min_clearance": 0},
        ),
        Document(
            page_content="Engineering production incident procedures are internal.",
            metadata={"source": "engineering_runbook.md", "department": "engineering", "min_clearance": 1},
        ),
        Document(
            page_content="Executive compensation data is confidential.",
            metadata={"source": "executive_comp.md", "department": "executive", "min_clearance": 5},
        ),
    ],
    ids=["benefits", "eng-runbook", "exec-comp"],
)

def secure_search(user: User, query: str):
    access_filter={
        "$and":[
            {"min_clearance":{"$lte": user.clearance}},
            {
                "$or":[
                    {"department":"all"},
                    {"department": user.departement},
                ]
            }
        ]
    }
    return store.similarity_search(query,k=5,filter=access_filter)

employee = User("u-100","engineering",1)
for doc in secure_search(employee,"tell me about company policies"):
    print(f"{doc.metadata}-> {doc.page_content}")