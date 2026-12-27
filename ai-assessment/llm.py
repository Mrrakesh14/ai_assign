"""LLM connection for both tasks. Any OpenAI-compatible endpoint works."""
import os
from openai import OpenAI

MODEL = os.getenv("LLM_MODEL", "llama3.1")

def get_client() -> OpenAI:
    # Defaults target a local Ollama server, so no paid key is needed.
    return OpenAI(base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
                  api_key=os.getenv("LLM_API_KEY", "ollama"), timeout=120)

def tool_spec(name, description, model):
    """Build a tool definition from a Pydantic model (single source of truth)."""
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": model.model_json_schema()}}
