import mimetypes
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def analyze_image(img_path: str, prompt: str = "What is shown in this image?") -> str:
    mime_type, _ = mimetypes.guess_type(img_path)
    mime_type = mime_type or "image/jpeg"

    with open(img_path, "rb") as img:
        image_bytes = img.read()

    response = gemini_client.models.generate_content(
        model="gemini-3.6-flash",
        contents=[
            types.Part.from_bytes(
                data=image_bytes,
                mime_type=mime_type,
            ),
            prompt,  # Plain strings work directly without Part.from_text()
        ],
    )
    return response.text


def main():
    result = analyze_image("dog.jpg")
    print("\nIMAGE ANALYSIS\n")
    print(result)


if __name__ == "__main__":
    main()