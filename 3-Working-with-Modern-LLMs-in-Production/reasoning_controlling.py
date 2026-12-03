import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

"""
In porduction, use separate logic or 
use llm find the complexity of the prompt
"""


# Choosing Reasoning level (Dummy Function)
def choose_reasoning_effort(task_type: str) -> str:
    if task_type.lower() == "simple":
        return "low"
    elif task_type.lower() == "normal":
        return "medium"
    elif task_type.lower() == "complex":
        return "high"
    else:
        return "medium"


def ask_model(prompt: str, task_type: str):
    effort = choose_reasoning_effort(task_type)

    print(f"\nReasoning effort: {effort}")

    response = groq_client.chat.completions.create(
        model="OPENAI/gpt-oss-120b",
        temperature=0,
        reasoning_effort=effort,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content
    # return response


def main():

    print("\nREASONING MODEL DEMO")
    print("\nTask types:")
    print("simple")
    print("normal")
    print("complex") # didn't work for this. Check later.

    task_type = input("\nChoose task type: ").lower()
    prompt = input("\nEnter your question: ")

    try:
        result = ask_model(prompt, task_type)
        print("\nAI RESPONSE\n")
        print(result)
    except Exception as error:
        print("\nError:", error)


if __name__ == "__main__":
    main()
