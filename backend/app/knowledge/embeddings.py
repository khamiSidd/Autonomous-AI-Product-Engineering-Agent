import hashlib
import math
import re
from typing import Protocol

from backend.app.core.config import settings


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        ...

    def embed_query(self, text: str) -> list[float]:
        ...


class HashEmbeddingProvider:
    """Deterministic local feature-hashing baseline; not a semantic model."""

    DIMENSIONS = 384
    STOP_WORDS = {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "in", "is", "it", "of", "on", "or", "our", "the", "to", "we",
        "with", "should", "would", "could", "please", "need", "want",
    }

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.DIMENSIONS
        tokens = re.findall(r"[a-z0-9]+", text.lower())

        for token in tokens:
            if len(token) < 2 or token in self.STOP_WORDS:
                continue
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "big") % self.DIMENSIONS
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class ProviderEmbeddingAdapter:
    """Adapter for provider embeddings while keeping application code portable."""

    def __init__(self, provider: str, model_name: str) -> None:
        if provider == "google_genai":
            from langchain_google_genai import GoogleGenerativeAIEmbeddings

            self.model = GoogleGenerativeAIEmbeddings(model=model_name)
        elif provider == "openai":
            from langchain_openai import OpenAIEmbeddings

            self.model = OpenAIEmbeddings(model=model_name)
        else:
            raise ValueError(f"Unsupported embedding provider: {provider}")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.model.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self.model.embed_query(text)


def build_embedding_provider() -> EmbeddingProvider:
    provider = (settings.embedding_provider or settings.llm_provider).strip().lower()

    if provider == "mock":
        return HashEmbeddingProvider()

    if provider not in {"google_genai", "openai"}:
        raise ValueError(
            f"Unsupported APP_EMBEDDING_PROVIDER '{provider}'. "
            "Use 'mock', 'google_genai', or 'openai'."
        )

    model_name = settings.embedding_model.strip()
    if not model_name:
        model_name = (
            "gemini-embedding-2-preview"
            if provider == "google_genai"
            else "text-embedding-3-small"
        )

    try:
        return ProviderEmbeddingAdapter(provider, model_name)
    except ImportError as exc:
        package = (
            "requirements-gemini.txt"
            if provider == "google_genai"
            else "requirements-openai.txt"
        )
        raise RuntimeError(
            f"The {provider} embedding integration is not installed. "
            f"Install it with: pip install -r {package}"
        ) from exc


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    return dot / (left_norm * right_norm)
