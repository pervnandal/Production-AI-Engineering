from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import os

load_dotenv()

# Setting env variable
if not os.getenv("GROQ_API_KEY"):
    print("❌Groq key is not available")
else:
    print("✅Groq key loaded")

# LLM
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

# user query
question = "When does my subscription renew?"

# approach 1 -> No context, only trying an improved prompt
prompt_engineering_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            You are an extremely accurate customer
            support assistant.

            Think carefully before answering.

            Give the most precise answer possible.
            """,
        ),
        ("human", "{question}"),
    ]
)

# chain
prompt_chain = prompt_engineering_prompt | llm

# response
response1 = prompt_chain.invoke({"question": question})


print("\nPROMPT ENGINEERING ONLY")
print("-" * 50)
print(response1.content)


# Approach 2 -> giving user context
customer_context = """
CUSTOMER:

Customer ID: 101

Plan: AI Pro

Subscription Status: Active

Renewal Date: September 20
"""


context_engineering_prompt = (
    ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """
You are a customer support assistant.

Use the supplied customer information
to answer the question.
"""
            ),
            (
                "human",
                """
CUSTOMER INFORMATION:

{context}


QUESTION:

{question}
"""
            )
        ]
    )
)


context_chain = (
    context_engineering_prompt
    | llm
)


response2 = context_chain.invoke(
    {
        "context": customer_context,
        "question": question
    }
)


print("\nCONTEXT ENGINEERING")
print("-" * 50)

print(
    response2.content
)
