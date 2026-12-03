import os
from pydantic import BaseModel, ConfigDict
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


class Person(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    age: int
    job: str
    city: str
    email: str


# Extract person information
def extract_info(text: str):
    response = client.chat.completions.create(
        model="OPENAI/gpt-oss-120b",
        temperature=0,
        messages=[
            {"role": "system", "content": "Extract person's information"},
            {"role": "user", "content": text},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "person_info",
                "strict": True,
                "schema": Person.model_json_schema(),
            },
        },
    )
    raw_json = response.choices[0].message.content
    return Person.model_validate_json(raw_json)


def main():
    text = """
    John is 28 years old.
    He works as an AI Engineer.
    He currently lives in Delhi.
    His email address is john.doe@example.com.
    He is passionate about developing innovative AI solutions 
    and enjoys hiking in his free time.
    """

    person = extract_info(text)
    person.model_dump_json(indent=2)

    print("\nSTRUCTURED RESULT")
    print("\nName:", person.name)
    print("Age:", person.age)
    print("Job:", person.job)
    print("City:", person.city)
    print("Email:", person.email)


if __name__ == "__main__":
    main()
