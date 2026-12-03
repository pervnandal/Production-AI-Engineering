from groq import Groq
from google import genai
import os


class LLMGateway:
    def __init__(self):
        self.groq = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.gemini = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    # Groq Model
    def _groq(self, prompt):
        response = self.groq.chat.completions.create(
            model="openai/gpt-oss-20b",
            temperature=0.7,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content

    # Gemini Model
    def _gemini(self, prompt):
        response = self.gemini.models.generate_content(
            model="gemini-3-flash-preview", contents=prompt
        )
        return response.text

    def generate(self, provider: str, prompt):
        provider = provider.lower()
        if provider == "groq":
            return self._groq(prompt)
        if provider == "gemini":
            return self._gemini(prompt)
        raise ValueError(f"Unsupported provider: {provider}")
