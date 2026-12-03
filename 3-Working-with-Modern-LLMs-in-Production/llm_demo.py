import os
from dotenv import load_dotenv
from groq import Groq
from google import genai

load_dotenv()

# Gemini Client
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Groq Client
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))


# Gemini Model
def ask_gemini(prompt):
    response = gemini_client.models.generate_content(
        model="gemini-3-flash-preview", contents=prompt
    )
    return response.text


# Groq Model
def ask_groq(prompt):
    response = groq_client.chat.completions.create(
        model="openai/gpt-oss-20b",
        # temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def main():
    try:
        model_choice = input("""
            Which do you want to choose:
            1. Gemini
            2. Groq
            
            Enter your choice(1 or 2): """)

        prompt = input("Enter your prompt: ")

        response = ask_gemini(prompt) if model_choice == 1 else ask_groq(prompt)
        print(f"LLM answer:\n{response}")
    except Exception as e:
        print("Something went wrong.")


if __name__ == "__main__":
    main()
