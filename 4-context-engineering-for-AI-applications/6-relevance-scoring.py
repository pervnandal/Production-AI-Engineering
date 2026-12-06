import re
from typing import List
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

load_dotenv()


llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

# DOCUMENTS
documents = [
    {
        "id": 1,
        "text": (
            "FastAPI applications can " "be containerized and deployed " "using Docker."
        ),
    },
    {"id": 2, "text": ("Toyota manufactures " "hybrid vehicles.")},
    {
        "id": 3,
        "text": ("Docker packages applications " "and dependencies into containers."),
    },
    {"id": 4, "text": ("Python was created by " "Guido van Rossum.")},
    {"id": 5, "text": ("FastAPI applications can " "run using Uvicorn.")},
]


STOP_WORDS = {"the", "a", "an", "is", "to", "using", "how", "do", "i", "can", "my"}


# TOKENIZER
def tokenize(text: str) -> set[str]:
    words = re.findall(r"\b[a-zA-Z]+\b", text.lower())
    return {word for word in words if word not in STOP_WORDS}


# RELEVANCE SCORE
def calculate_relevance(question: str, document: str) -> float:
    question_words = tokenize(question)
    document_words = tokenize(document)

    if not question_words:
        return 0.0

    common_words = question_words & document_words
    return len(common_words) / len(question_words)


# RETRIEVER
def retrieve_documents(question: str, top_k: int = 3) -> List[dict]:
    results = []
    for document in documents:
        score = calculate_relevance(question, document["text"])
        results.append({**document, "score": score})
    results.sort(key=lambda item: item["score"], reverse=True)

    return results[:top_k]


# QUESTION
question = "How can I deploy " "FastAPI using Docker?"

# RETRIEVE BEST CONTEXT
results = retrieve_documents(question, top_k=3)

print("\nRETRIEVED DOCUMENTS")
print("-" * 50)

for result in results:
    print(f"""
Score:
{result['score']:.2f}

Document:
{result['text']}
""")
# BUILD CONTEXT
context = "\n\n".join(result["text"] for result in results)

# LANGCHAIN PROMPT
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
You are a technical instructor.

Answer using only the provided
context.
""",
        ),
        (
            "human",
            """
CONTEXT: {context}

QUESTION: {question}
""",
        ),
    ]
)

chain = prompt | llm

response = chain.invoke({"context": context, "question": question})

print("\nFINAL ANSWER")
print("-" * 50)
print(response.content)
