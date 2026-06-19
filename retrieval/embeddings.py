# # retrieval/embeddings.py
# import requests

# class Embedder:
#     def __init__(self, model_name: str = "nomic-embed-text"):
#         self.model_name = model_name
#         self.url        = "http://localhost:11434/api/embeddings"

#     def embed(self, texts) -> list:
#         if isinstance(texts, str):
#             texts = [texts]
#         result = []
#         for text in texts:
#             r = requests.post(self.url,
#                 json={"model": self.model_name, "prompt": text}, timeout=30)
#             r.raise_for_status()
#             result.append(r.json()["embedding"])
#         return result

#     def embed_one(self, text: str) -> list:
#         return self.embed(text)[0]

#     def __call__(self, texts) -> list:
#         return self.embed(texts)
# retrieval/embeddings.py

import os
import requests
from dotenv import load_dotenv

# Load .env
load_dotenv()


class Embedder:
    def __init__(self, model_name: str = None):

        # Environment variables
        ollama_base = os.getenv("OLLAMA_URL", "http://localhost:11434")

        # Default model fallback
        self.model_name = model_name or os.getenv(
            "EMBED_MODEL",
            "nomic-embed-text"
        )

        # Embedding endpoint
        self.url = f"{ollama_base}/api/embeddings"

    def embed(self, texts) -> list:

        # Single string → list
        if isinstance(texts, str):
            texts = [texts]

        result = []

        for text in texts:

            r = requests.post(
                self.url,
                json={
                    "model": self.model_name,
                    "prompt": text
                },
                timeout=30
            )

            r.raise_for_status()

            data = r.json()

            result.append(data["embedding"])

        return result

    def embed_one(self, text: str) -> list:
        return self.embed(text)[0]

    def __call__(self, texts) -> list:
        return self.embed(texts)