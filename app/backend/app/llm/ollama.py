"""Ollama local (ex.: qwen2.5:7b, llama3.1:8b). Saída forçada pelo JSON schema no campo `format`."""
from .. import config
from ._http import post_json
from .base import LLM, parse_json


class OllamaLLM(LLM):
    def __init__(self):
        self.name = f"ollama:{config.LLM_MODEL}"

    def chat_json(self, system: str, user: str, schema: dict) -> dict:
        data = post_json(f"{config.OLLAMA_URL.rstrip('/')}/api/chat", {
            "model": config.LLM_MODEL, "stream": False, "format": schema,
            "options": {"temperature": 0, "num_ctx": 8192},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        })
        return parse_json(data["message"]["content"])
