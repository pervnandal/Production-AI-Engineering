import re
from typing import List
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
import uvicorn

load_dotenv()

# CREATE LLM
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

# FASTAPI APPLICATION
app = FastAPI(
    title="Context-Aware Research Assistant",
    description=(
        "A beginner-friendly Context "
        "Engineering project using "
        "LangChain and Groq."
    ),
)


# SIMPLE KNOWLEDGE BASE
DOCUMENTS = [
    {
        "id": 1,
        "title": ("Context Engineering"),
        "content": """
Context engineering is the process of selecting, organizing, retrieving,
and managing the information supplied to an AI model.

Context may include instructions, conversation history, retrieved
documents, user information, database records, memory, and tool outputs.
""",
    },
    {
        "id": 2,
        "title": ("Prompt Engineering"),
        "content": """
Prompt engineering focuses on designing instructions that guide
how an AI model should behave and respond.

Context engineering is broader. It determines what information
should be available to the model when processing a request.
""",
    },
    {
        "id": 3,
        "title": ("Context Compression"),
        "content": """
Context compression reduces the amount of information supplied
to an LLM while trying to preserve the information that matters.

Conversation summarization is one common context compression technique.
""",
    },
    {
        "id": 4,
        "title": ("Just-in-Time Retrieval"),
        "content": """
Just-in-time context retrieval means retrieving information only
when it becomes useful for the current task.

This helps prevent unnecessary information from 
continuously occupying the model's context.
""",
    },
    {
        "id": 5,
        "title": ("Context Pollution"),
        "content": """
Context pollution happens when irrelevant, outdated, duplicated,
or contradictory information is supplied to the model.

Applications should filter, update, summarize, 
or remove unnecessary context.
""",
    },
    {
        "id": 6,
        "title": "RAG",
        "content": """
Retrieval-Augmented Generation, also called RAG, retrieves
relevant external knowledge before asking an LLM to generate an answer.

RAG can be one component inside a larger context engineering system.
""",
    },
    {
        "id": 7,
        "title": ("Context Evaluation"),
        "content": """
Context evaluation measures whether the information supplied to an 
LLM is relevant, complete, and useful for answering the current question.
""",
    },
]


# REQUEST MODEL
class ResearchRequest(BaseModel):
    question: str


# STOP WORDS
STOP_WORDS = {
    "the",
    "a",
    "an",
    "is",
    "are",
    "what",
    "how",
    "why",
    "of",
    "to",
    "in",
    "and",
    "for",
    "it",
    "does",
    "do",
}


# TOKENIZER
def tokenize(text: str) -> set[str]:
    words = re.findall(r"\b[a-zA-Z]+\b", text.lower())
    return {word for word in words if word not in STOP_WORDS}


# CALCULATE RELEVANCE
def calculate_relevance(question: str, document: str) -> float:
    question_words = tokenize(question)
    document_words = tokenize(document)
    if not question_words:
        return 0.0

    common_words = question_words & document_words
    return len(common_words) / len(question_words)


# RETRIEVE DOCUMENTS
def retrieve_documents(question: str, top_k: int = 3) -> List[dict]:
    results = []
    for document in DOCUMENTS:
        searchable_text = document["title"] + " " + document["content"]
        score = calculate_relevance(question, searchable_text)

        # Completely ignore irrelevant documents.
        if score > 0:
            results.append({**document, "score": score})

    # Highest score first
    results.sort(key=lambda item: item["score"], reverse=True)

    # Return only top K
    return results[:top_k]


# BUILD CONTEXT
def build_context(documents: List[dict]) -> str:
    if not documents:
        return "No relevant research context was found."

    context_sections = []
    for document in documents:
        section = f"""
================================
SOURCE
================================

Title: {document['title']}
Relevance Score: {document['score']:.2f}
Content: {document['content']}
"""
    context_sections.append(section)
    return "\n".join(context_sections)


# CREATE LANGCHAIN PROMPT
research_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
You are a beginner-friendly AI Engineering research assistant.

Follow these rules:

1. Answer using the provided context.
2. Do not invent information that is not supported by the context.
3. If the context does not contain enough information, clearly say so.
4. Explain technical concepts in simple language.
5. Keep the answer focused on the user's question.
""",
        ),
        (
            "human",
            """
==============================
RESEARCH CONTEXT
==============================
{context}

==============================
USER QUESTION
==============================
{question}
""",
        ),
    ]
)

# CREATE LANGCHAIN CHAIN
research_chain = research_prompt | llm


# GENERATE ANSWER
def generate_answer(question: str, context: str) -> str:
    response = research_chain.invoke({"question": question, "context": context})
    return response.content


# HOME ROUTE
@app.get("/")
def home():
    return {"message": ("Context-Aware Research " "Assistant is running.")}


# RESEARCH ROUTE
@app.post("/research")
def research(request: ResearchRequest):
    # STEP 1: Receive user question
    question = request.question

    # STEP 2: Retrieve relevant documents
    documents = retrieve_documents(question=question, top_k=3)

    # STEP 3: Build context
    context = build_context(documents)

    # STEP 4: Ask LLM
    answer = generate_answer(question=question, context=context)

    # STEP 5: PREPARE SOURCES
    sources = [
        {
            "id": document["id"],
            "title": (document["title"]),
            "relevance_score": round(document["score"], 2),
        }
        for document in documents
    ]

    # STEP 6: RETURN RESULT
    return {
        "question": question,
        "sources": sources,
        "context_used": context,
        "answer": answer,
    }


# Run the application directly
if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
