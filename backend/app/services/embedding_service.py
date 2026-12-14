from dotenv import load_dotenv

load_dotenv()
import os

from openai import OpenAI


client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)


def generate_embedding(text: str):
    if not text.strip():
        raise ValueError("Input text cannot be empty")

    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )

    return response.data[0].embedding


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    if any(not text.strip() for text in texts):
        raise ValueError("Input texts cannot be empty")

    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=texts
    )

    sorted_data = sorted(response.data, key=lambda item: item.index)

    return [item.embedding for item in sorted_data]
