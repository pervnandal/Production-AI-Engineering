import os
from statistics import mean
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import Pinecone

load_dotenv()

# 1. Configuration
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "production-rag")

# New namespace specifically for evaluation
NAMESPACE = "topic-13-evaluation"

# 2. Create Evaluation Documents
evaluation_documents = [
    Document(
        page_content="""
            Employee Handbook

            Leave Policy:
            Full-time employees receive 20 paid leave days per year.

            Unused leave can carry over up to 5 days.
            Employees should request planned leave through the HR portal.
            """,
        metadata={
            "source": "handbook.md",
            "topic": "leave_policy",
        },
    ),
    Document(
        page_content="""
            Engineering Policy

            Learning and Development:
            Engineering employees receive a $1,500 annual learning budget.

            The budget can be used for approved courses,
            books, conferences, and technical certifications.
            """,
        metadata={
            "source": "engineering_policy.md",
            "topic": "learning_budget",
        },
    ),
    # Some additional documents make retrieval evaluation more realistic.
    Document(
        page_content="""
            Remote Work Policy

            Employees may work remotely up to three days per week.
            Team-specific arrangements require manager approval.
            """,
        metadata={
            "source": "remote_work.md",
            "topic": "remote_work",
        },
    ),
    Document(
        page_content="""
            Employee Benefits

            Employees may receive health insurance,
            wellness benefits, and home-office support.
            """,
        metadata={
            "source": "benefits.md",
            "topic": "benefits",
        },
    ),
]

# 3. Evaluation Dataset
EVAL_SET = [
    {
        "question": "How many paid leave days do employees receive?",
        "expected_source": "handbook.md",
        "reference_answer": "Employees receive 20 paid leave days per year.",
    },
    {
        "question": "What is the engineering annual learning budget?",
        "expected_source": "engineering_policy.md",
        "reference_answer": "Engineering employees receive a $1,500 annual learning budget.",
    },
]

# =========================================================
# 4. LLM Judge Output Schema
# =========================================================


class JudgeResult(BaseModel):
    grounded: bool
    relevant: bool
    score: int = Field(ge=1, le=5)
    reason: str


# =========================================================
# 5. Connect to Pinecone
# =========================================================

embeddings = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

store = PineconeVectorStore(
    index=pc.Index(INDEX_NAME),
    embedding=embeddings,
    namespace=NAMESPACE,
)

# 6. Add Documents to the New Namespace
print("Adding evaluation documents to Pinecone...")

store.add_documents(
    evaluation_documents,
    ids=[
        "handbook-leave-policy",
        "engineering-learning-budget",
        "remote-work-policy",
        "employee-benefits",
    ],
)

print(f"Documents successfully added to namespace: {NAMESPACE}")

# 7. Create LLM + Judge
llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
    temperature=0,
)

judge = llm.with_structured_output(JudgeResult)

# 8. Run Evaluation
hits = []
generation_score = []

print("\nStarting rag evaluation")
for case in EVAL_SET:
    print(f"\n{"="*60}")

    # retrieval evaluation
    docs = store.similarity_search(case["question"], k=5)

    sources = [d.metadata.get("source") for d in docs]
    hit = case["expected_source"] in sources

    hits.append(1 if hit else 0)

    print(f"\nQuestion: {case["question"]}")
    print("\nRetrieved Sources:")
    for source in sources:
        print("-", source)

    print(f"\nExpected Source: {case['expected_source']}")
    print(f"\nRetrieval hit: {hit}")

    # Build Context
    context = "\n\n".join(d.page_content for d in docs)

    # Generate Rag Answer
    answer = llm.invoke(f"""
        Answer only from the provided context.
        
        Context:
        {context}
        
        Question:
        {case['question']}
        """).content

    print(f"\nGenerated Answer: {answer}")

    # Evaluate Generation
    judgement = judge.invoke(f"""
        Evaluate this RAG output.
        
        Question:
        {case['question']}
        
        Reference Answer:
        {case['reference_answer']}
        
        Retrieved Context:
        {context}
        
        Generated Answer:
        {answer}
        
        Evaluation Rules:
        
        Grounded:
        All factual claims must be supported
        by the retrieved context.
        
        Relevant:
        The answer must directly answer
        the user's question.
        
        Score:
        1 = very poor
        2 = poor
        3 = acceptable
        4 = good
        5 = excellent
        """)

    generation_score.append(judgement.score)
    print(f"\nLLM judge: {judgement.model_dump}")

# 9. Final Evaluation Result
print(f"\n{"="*60}")
print("FINAL EVALUATION RESULTS")
print("=" * 60)

print("Hit@5:", mean(hits))

print("Average Generation Score:", mean(generation_score))
