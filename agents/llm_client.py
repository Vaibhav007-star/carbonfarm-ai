"""
Unified LLM Client for CarbonFarm.
Supports Groq (Llama-3.3-70B), local Ollama, or deterministic offline synthesis.
"""

from __future__ import annotations

import os
from typing import TypeVar

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

T = TypeVar("T", bound=BaseModel)


def get_llm_status() -> str:
    """Determine active LLM provider based on environment and availability."""
    provider = os.getenv("LLM_PROVIDER", "auto").strip().lower()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()

    if provider == "offline":
        return "offline"
    if provider == "groq" or (provider == "auto" and groq_key):
        return "groq"
    if provider == "ollama":
        return "ollama"

    # In auto mode without Groq key, check if Ollama is reachable quickly
    if provider == "auto":
        try:
            import httpx

            base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            resp = httpx.get(f"{base_url}/api/tags", timeout=0.6)
            if resp.status_code == 200:
                return "ollama"
        except Exception:
            pass
    return "offline"


def invoke_structured_or_fallback(
    prompt: str,
    schema: type[T],
    fallback_obj: T,
) -> tuple[T, str]:
    """
    Attempt structured LLM generation via Groq or Ollama.
    Always returns a valid Pydantic instance + provider name, falling back cleanly if offline.
    """
    provider = get_llm_status()
    if provider == "offline":
        return fallback_obj, "offline-deterministic"

    try:
        if provider == "groq":
            from langchain_groq import ChatGroq

            llm = ChatGroq(
                model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                api_key=os.getenv("GROQ_API_KEY"),
                temperature=0.2,
                max_retries=1,
            ).with_structured_output(schema)
            result = llm.invoke(prompt)
            return result, f"groq:{os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')}"

        if provider == "ollama":
            from langchain_ollama import ChatOllama

            llm = ChatOllama(
                model=os.getenv("OLLAMA_MODEL", "llama3.1"),
                base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
                temperature=0.2,
            ).with_structured_output(schema)
            result = llm.invoke(prompt)
            return result, f"ollama:{os.getenv('OLLAMA_MODEL', 'llama3.1')}"
    except Exception:
        pass

    return fallback_obj, "offline-deterministic (fallback)"
