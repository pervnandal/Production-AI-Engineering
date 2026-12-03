from llm_gateway import LLMGateway
from dotenv import load_dotenv

load_dotenv()

gateway = LLMGateway()


def main():
    print(f"\n{"-"*20} LLM GATEWAY {"-"*20}")
    provider = input("""Choose a provider: 
        groq
        gemini
        
        enter your choice: """)

    prompt = input("\nEnter prompt: ")

    try:
        answer = gateway.generate(provider=provider, prompt=prompt)
        print("---- AI RESPONSE ----")
        print(answer)
    except Exception as e:
        print(f"Error occured: \n{e}")


if __name__ == "__main__":
    main()
