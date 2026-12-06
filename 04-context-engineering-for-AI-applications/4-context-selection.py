from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

load_dotenv()

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

# DIFFERENT CONTEXT SOURCES
USER_MEMORY = """
Name: Alex
Preferred response style: Simple explanations
"""

ORDER_DATABASE = {"ORD-1001": {"product": "Laptop", "status": "Shipped"}}

COMPANY_POLICY = """
Products may be returned
within 30 days.
"""


# DETECT WHAT CONTEXT IS NEEDED
def detect_context_needed(question: str):
    question_lower = question.lower()
    return {
        "memory": ("my" in question_lower),
        "order": ("order" in question_lower or "shipping" in question_lower),
        "policy": ("return" in question_lower or "policy" in question_lower),
    }


# BUILD ONLY REQUIRED CONTEXT
def select_context(question: str, order_id: str | None = None):
    requirements = detect_context_needed(question)
    context_parts = []
    # Add memory if needed
    if requirements["memory"]:
        context_parts.append(f"""
USER MEMORY:
{USER_MEMORY}
""")

    # Add order information if needed
    if requirements["order"] and order_id:
        order = ORDER_DATABASE.get(order_id)
        if order:
            context_parts.append(f"""
ORDER INFORMATION:
Order ID: {order_id}
Product: {order['product']}
Status: {order['status']}
""")

    # Add policy if needed
    if requirements["policy"]:
        context_parts.append(f"""
COMPANY POLICY:
{COMPANY_POLICY}
""")
    return "\n".join(context_parts)

# CREATE LANGCHAIN PROMPT
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
You are a customer support assistant.

Use only the relevant context supplied
to answer the customer.
""",
        ),
        (
            "human",
            """
CONTEXT:
{context}

QUESTION:
{question}
""",
        ),
    ]
)


chain = prompt | llm

# QUESTION
question = "What is the status of my order?"

# SELECT CONTEXT
context = select_context(question=question, order_id="ORD-1001")


print("\nSELECTED CONTEXT")
print("-" * 50)

print(context)

# GET LLM RESPONSE
response = chain.invoke({"context": context, "question": question})

print("\nANSWER")
print("-" * 50)

print(response.content)
