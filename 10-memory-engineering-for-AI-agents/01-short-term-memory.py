import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.environ["GROQ_API_KEY"])
MODEL = os.getenv("GROQ_MODEL")

history = [{"role": "system", "content": "answer briefly and preciesly"}]


def chat(message: str):
    history.append({"role": "user", "content": message})
    response = client.chat.completions.create(
        model=MODEL, messages=history, temperature=0.2
    )
    answer = response.choices[0].message.content
    history.append({"role": "assistant", "content": answer})
    if len(history) > 9:
        history[:] = [history[0]] + history[-8:]
    return answer


print(chat("my favourite database is postgres!"))
print(chat("what is my favourite database?"))

