"""Servidor compatível com a API OpenAI: Google Gemini, LM Studio, vLLM, llama.cpp server, OpenRouter, Groq...

Se a cota de um modelo acabar (ex.: limite diário do plano gratuito do Gemini), passa para o próximo de
LLM_FALLBACK_MODELS. Se um modelo estiver sobrecarregado (503), tenta o próximo só naquela chamada.
Quando a cota de todos acaba, levanta QuotaExceeded e a análise segue no modo sem IA, sem esperar.
"""
import threading
import time

import httpx

from .. import config
from ._http import QuotaExceeded, post_json
from .base import LLM, parse_json

DEAD_RESET_S = 6 * 3600  # depois de 6 h, volta a testar os modelos que estavam sem cota
BUSY_S = 300             # modelo sobrecarregado fica no fim da fila por 5 min


class OpenAICompatLLM(LLM):
    batch_native = True

    def __init__(self):
        self.models = [config.LLM_MODEL] + [m for m in config.LLM_FALLBACK_MODELS if m != config.LLM_MODEL]
        self.dead: set[str] = set()  # modelos sem cota hoje
        self.dead_since = time.time()
        self.busy_until: dict[str, float] = {}  # modelo sobrecarregado (503) vai para o fim da fila por alguns minutos
        self.preferred: str | None = None
        self._lock = threading.Lock()
        self.use_schema = True
        self.use_effort = bool(config.LLM_REASONING_EFFORT)

    def _available(self) -> list[str]:
        if self.dead and time.time() - self.dead_since > DEAD_RESET_S:  # a cota diária volta: testa de novo
            self.dead, self.dead_since = set(), time.time()
        return [m for m in self.models if m not in self.dead]

    @property
    def model(self) -> str:
        order = self._order()
        return order[0] if order else self.models[-1]

    @property
    def name(self) -> str:
        return f"openai:{self.model}"

    @property
    def exhausted(self) -> bool:
        return not self._available()

    def chat_json(self, system: str, user: str, schema: dict) -> dict:
        """1ª volta: cada modelo uma vez, sem insistir (503 = sobrecarregado, passa logo para o próximo).
        2ª volta, só se todos estavam sobrecarregados: tenta de novo com as esperas normais."""
        busy = None
        for patient in (False, True):
            for model in self._order():
                try:
                    out = self._call(model, system, user, schema, None if patient or len(self._available()) == 1 else 0)
                    self.preferred = model  # as próximas chamadas começam pelo modelo que está respondendo
                    return out
                except QuotaExceeded:  # cota do dia acabou: abandona este modelo de vez
                    with self._lock:
                        if not self.dead:
                            self.dead_since = time.time()
                        self.dead.add(model)
                except (httpx.HTTPStatusError, httpx.TimeoutException) as e:  # sobrecarregado ou lento: próximo modelo
                    if isinstance(e, httpx.HTTPStatusError) and e.response.status_code not in (500, 502, 503, 504):
                        raise
                    self.busy_until[model] = time.time() + BUSY_S
                    busy = e
            if self.exhausted:
                break
        if busy is not None and not self.exhausted:
            raise busy
        raise QuotaExceeded("cota esgotada em todos os modelos configurados")

    def _order(self) -> list[str]:
        av = self._available()
        if self.preferred in av:
            av = [self.preferred] + [m for m in av if m != self.preferred]
        now = time.time()
        return sorted(av, key=lambda m: self.busy_until.get(m, 0) > now)  # sobrecarregados por último (ordem estável)

    def _call(self, model: str, system: str, user: str, schema: dict, retries: int | None = None) -> dict:
        headers = {"Authorization": f"Bearer {config.OPENAI_API_KEY}"} if config.OPENAI_API_KEY else {}
        url = f"{config.OPENAI_BASE_URL.rstrip('/')}/chat/completions"
        while True:
            body = {"model": model, "temperature": 0,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
            if self.use_effort:
                body["reasoning_effort"] = config.LLM_REASONING_EFFORT
            body["response_format"] = ({"type": "json_schema", "json_schema": {"name": "saida", "schema": schema}}
                                       if self.use_schema else {"type": "json_object"})
            try:
                data = post_json(url, body, headers, retries)
                return parse_json(data["choices"][0]["message"]["content"])
            except httpx.HTTPStatusError as e:  # servidor sem suporte a reasoning_effort ou json_schema
                if e.response.status_code not in (400, 422):
                    raise
                if self.use_effort:
                    self.use_effort = False
                elif self.use_schema:
                    self.use_schema = False
                else:
                    raise
