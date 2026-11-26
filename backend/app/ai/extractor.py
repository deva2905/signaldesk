import json
import math
from typing import List, Optional
import httpx

from app.core.config import settings
from app.schemas.event import ExtractedEvent

SYSTEM_PROMPT = """You are an event extraction engine for Bengaluru (Bangalore), India.
Given a news headline and summary, extract structured JSON with these exact keys:
- category: one of ["Flood", "Traffic", "Power Outage", "Water Supply", "Crime / Security", "Infrastructure", "Weather", "Other"]
- location: the most specific Bengaluru locality/neighbourhood/landmark mentioned (e.g., "Indiranagar", "Silk Board", "Whitefield"). If none is mentioned, use "Bengaluru".
- event_date: YYYY-MM-DD if mentioned, else null
- severity: one of ["Low", "Medium", "High"]
- description: a crisp 1-sentence factual summary of the incident
- entities: list of key organisations/agencies involved (e.g., ["BBMP", "BESCOM", "BMRCL"])

Return ONLY valid JSON matching this schema."""


def _extract_ollama(text: str, client: httpx.Client) -> Optional[ExtractedEvent]:
    payload = {
        "model": settings.ollama_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "format": ExtractedEvent.model_json_schema(),
        "stream": False,
        "options": {"temperature": 0.0},
    }
    resp = client.post(f"{settings.ollama_url}/api/chat", json=payload, timeout=45.0)
    resp.raise_for_status()
    content = resp.json()["message"]["content"]
    return ExtractedEvent.model_validate_json(content)


def _extract_groq(text: str, client: httpx.Client) -> Optional[ExtractedEvent]:
    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY is not set.")
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "llama-3.1-8b-instant",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.0,
    }
    resp = client.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=30.0,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return ExtractedEvent.model_validate(json.loads(content))


def extract_event(text: str, client: httpx.Client) -> Optional[ExtractedEvent]:
    try:
        if settings.llm_provider.lower() == "groq":
            return _extract_groq(text, client)
        return _extract_ollama(text, client)
    except Exception as e:
        print(f"LLM extraction failed ({settings.llm_provider}): {e}")
        return None


def get_embedding(text: str, client: httpx.Client) -> Optional[List[float]]:
    """Uses local Ollama all-minilm when running locally; returns None in cloud mode."""
    if settings.llm_provider.lower() != "ollama":
        return None
    try:
        resp = client.post(
            f"{settings.ollama_url}/api/embed",
            json={"model": settings.ollama_embed_model, "input": text},
            timeout=15.0,
        )
        resp.raise_for_status()
        embeddings = resp.json().get("embeddings", [])
        return embeddings[0] if embeddings else None
    except Exception:
        return None


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)