"""Configuração lida do ambiente (.env). Nenhuma chave fica no código."""
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


DATABASE_URL = _env("DATABASE_URL", f"sqlite:///{BASE.parent / 'data' / 'ssdf.db'}")
UPLOAD_DIR = Path(_env("UPLOAD_DIR", str(BASE.parent / "data" / "uploads")))
CATALOG_DIR = Path(_env("CATALOG_DIR", str(BASE.parents[2] / "catalog" / "ssdf-1.1")))
SAMPLES_DIR = Path(_env("SAMPLES_DIR", str(BASE.parents[2] / "samples")))
MAX_UPLOAD_MB = int(_env("MAX_UPLOAD_MB", "25"))

LLM_PROVIDER = _env("LLM_PROVIDER", "mock")  # mock | ollama | openai
LLM_MODEL = _env("LLM_MODEL", "qwen2.5:7b")
OLLAMA_URL = _env("OLLAMA_URL", "http://localhost:11434")
OPENAI_BASE_URL = _env("OPENAI_BASE_URL", "http://localhost:1234/v1")
OPENAI_API_KEY = _env("OPENAI_API_KEY")
LLM_TIMEOUT = float(_env("LLM_TIMEOUT", "120"))
LLM_RETRIES = int(_env("LLM_RETRIES", "2"))
# modelos reserva (separados por vírgula), usados quando a cota do LLM_MODEL acaba
LLM_FALLBACK_MODELS = [m.strip() for m in _env("LLM_FALLBACK_MODELS").split(",") if m.strip()]
LLM_REASONING_EFFORT = _env("LLM_REASONING_EFFORT")  # ex.: low (menos "pensamento" = resposta mais rápida)
# tarefas avaliadas por chamada (1 = uma chamada por tarefa) e chamadas simultâneas
LLM_BATCH_SIZE = max(1, int(_env("LLM_BATCH_SIZE", "1")))
LLM_CONCURRENCY = max(1, int(_env("LLM_CONCURRENCY", "2")))

TOP_K = int(_env("TOP_K", "5"))            # trechos enviados à IA por tarefa
CHUNK_CHARS = int(_env("CHUNK_CHARS", "900"))
CORS_ORIGINS = [o for o in _env("CORS_ORIGINS", "http://localhost:5173").split(",") if o]
