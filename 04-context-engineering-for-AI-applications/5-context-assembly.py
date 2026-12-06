from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

load_dotenv()

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

# CONTEXT SOURCES
SYSTEM_INSTRUCTION = """
You are an AI Engineering instructor.

Explain technical concepts in
beginner-friendly language.

Give practical examples.
"""

USER_PROFILE = {"name": "Alex", "level": "Beginner", "interest": "AI Engineering"}

MEMORY = """
The user already understands
basic Python.
"""

RETRIEVED_KNOWLEDGE = """
FastAPI is a modern Python framework
used for building APIs.

FastAPI applications are commonly
served using ASGI servers such as
Uvicorn.
"""

TOOL_RESULT = """
Project Python version: 3.12
"""


# CONTEXT BUILDER
def build_context(question: str) -> str:
    context = f"""
==============================
SYSTEM INSTRUCTIONS
==============================
{SYSTEM_INSTRUCTION}

==============================
USER PROFILE
==============================
Name: {USER_PROFILE['name']}
Level: {USER_PROFILE['level']}
Interest: {USER_PROFILE['interest']}

==============================
MEMORY
==============================
{MEMORY}

==============================
RETRIEVED KNOWLEDGE
==============================
{RETRIEVED_KNOWLEDGE}

==============================
TOOL RESULT
==============================
{TOOL_RESULT}

==============================
CURRENT QUESTION
==============================
{question}
"""
    return context


# LANGCHAIN PROMPT
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
Answer using the context provided
by the application.
""",
        ),
        ("human", "{context}"),
    ]
)

chain = prompt | llm

# QUESTION
question = "What is FastAPI and why should I use it?"

# DYNAMICALLY BUILD CONTEXT
context = build_context(question)

print("\nFINAL CONTEXT")
print("-" * 50)
print(context)

# ASK MODEL
response = chain.invoke({"context": context})

print("\nANSWER")
print("-" * 50)
print(response.content)
