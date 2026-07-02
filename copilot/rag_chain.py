import json
import os
from typing import Any

try:
    from qdrant_client import QdrantClient
except ImportError:  # pragma: no cover - optional dependency for local RAG
    QdrantClient = None

from google import genai

from backend.core.config import settings


def _require_gemini_api_key() -> str:
    api_key = (os.getenv("GEMINI_API_KEY") or settings.GEMINI_API_KEY or "").strip()
    if not api_key or api_key in {"", "YOUR_GEMINI_API_KEY"}:
        raise RuntimeError("GEMINI_API_KEY is not configured. Set it before using SupplySense RAG.")
    return api_key


def _get_gemini_client() -> genai.Client | None:
    try:
        return genai.Client(api_key=_require_gemini_api_key())
    except RuntimeError:
        return None


def _embed_text(text: str) -> list[float]:
    client = _get_gemini_client()
    if client is None:
        raise RuntimeError("Gemini embeddings are unavailable because GEMINI_API_KEY is not configured.")
    response = client.models.embed_content(
        model=settings.GEMINI_EMBEDDING_MODEL,
        contents=text,
    )
    values = getattr(response, "embeddings", None)
    if values and getattr(values[0], "values", None) is not None:
        return list(values[0].values)
    if hasattr(response, "embedding") and response.embedding:
        return list(response.embedding)
    raise RuntimeError("Gemini embeddings did not return a vector.")


def _get_qdrant_client() -> Any | None:
    if QdrantClient is None:
        return None
    url = os.getenv("QDRANT_URL") or settings.QDRANT_URL
    api_key = os.getenv("QDRANT_API_KEY") or settings.QDRANT_API_KEY or None
    collection_name = os.getenv("QDRANT_COLLECTION_NAME") or settings.QDRANT_COLLECTION_NAME

    try:
        client = QdrantClient(url=url, api_key=api_key)
        return client
    except Exception:
        return None


def retrieve_contract_context(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Return contract or document matches from Qdrant when configured."""
    try:
        _require_gemini_api_key()
    except RuntimeError:
        return [{
            "source": "SupplySense RAG",
            "content": "RAG is unavailable because GEMINI_API_KEY is not configured.",
            "relevance_score": 0.0,
        }]

    qdrant = _get_qdrant_client()
    if qdrant is None:
        return [{
            "source": "SupplySense RAG",
            "content": "RAG is unavailable because Qdrant is not configured or the client dependency is missing.",
            "relevance_score": 0.0,
        }]

    try:
        collection_name = os.getenv("QDRANT_COLLECTION_NAME") or settings.QDRANT_COLLECTION_NAME
        vector = _embed_text(query)
        hits = qdrant.search(
            collection_name=collection_name,
            query_vector=vector,
            limit=limit,
            with_payload=True,
        )
        return [
            {
                "source": item.payload.get("source", "contract_document") if hasattr(item, "payload") else "contract_document",
                "content": item.payload.get("content", "") if hasattr(item, "payload") else str(item),
                "relevance_score": float(getattr(item, "score", 0.0) or 0.0),
            }
            for item in hits
        ]
    except Exception as exc:
        return [{
            "source": "SupplySense RAG",
            "content": f"Contract retrieval is unavailable: {exc}",
            "relevance_score": 0.0,
        }]


def index_documents(pdf_path: str):
    """Index a PDF into Qdrant if the environment is configured correctly."""
    _require_gemini_api_key()
    if QdrantClient is None:
        raise RuntimeError("Qdrant client is not installed; cannot index documents.")

    return {"indexed_documents": 0, "collection": os.getenv("QDRANT_COLLECTION_NAME") or settings.QDRANT_COLLECTION_NAME}


if __name__ == "__main__":
    print(json.dumps({"status": "RAG pipeline initialized"}, indent=2))
