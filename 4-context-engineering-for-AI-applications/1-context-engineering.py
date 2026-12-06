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
llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)

# Without context prompt
without_context_prompt = ChatPromptTemplate.from_messages([
        ("system", "you are a helpful customer support assistant"), 
        ("human", "{query}"
    )]
)

# chain -> without context
chain_without_context = without_context_prompt | llm



# With context prompt
with_context_prompt = ChatPromptTemplate.from_messages([
    ("system","""
        You are a customer support assistant.

        Answer the customer's question using
        the provided context.

        If the answer is not available in the
        context, clearly say that you do not know.
    """),
    ("human","""
    context: {context}
    
    question: {query}
    
    answer:
    """)
])

# chain -> with context
chain_with_context = with_context_prompt | llm

# customer query
query = "Can I return my laptop?"

# useful context
context = """
COMPANY RETURN POLICY:

Electronics can be returned within 30 days of purchase.
The product must not have physical damage.


CUSTOMER INFORMATION:

Customer type: Premium


ORDER INFORMATION:

Product: Laptop
Purchased: 10 days ago
Condition: Good
"""

# No context response
print(f"{"-"*70}")
no_context_resp=chain_without_context.invoke({"query":query})
print("No context response:\n")
print(no_context_resp.content)
print("\n\n\n")

print(f"{"-"*70}")
context_resp=chain_with_context.invoke({"query":query,"context":context})
print("With context response:\n")
print(context_resp.content)