"""Interface única de IA. A IA só SUGERE: o código confere a citação e calcula a nota; o humano valida.

Os quatro pontos de uso são métodos desta classe. Provedores reais implementam só `chat_json`;
o `MockLLM` sobrescreve os métodos com heurísticas determinísticas (modo sem IA e testes).
"""
import json
import re
from pathlib import Path

from . import schemas

PROMPTS = Path(__file__).parent / "prompts"


def prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")


def parse_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1] if start >= 0 else text)


BATCH_RULE = ("\n\nVocê receberá VÁRIAS tarefas, separadas por =====. Avalie cada uma de forma independente, usando só os "
              "trechos listados naquela tarefa, e devolva um item em \"tasks\" para CADA tarefa, com o seu \"task_id\".")


def _task_block(task: dict, hits: list) -> str:
    crit = "\n".join(f"- {c['id']}: {c['text']} (evidência esperada: {c['evidence']})" for c in task["criteria"])
    chunks = "\n\n".join(f"[chunk_id={h.chunk_id}] (documento: {h.doc_name}, tipo: {h.evidence_class})\n{h.text}" for h in hits) or "(nenhum trecho relevante encontrado)"
    return prompt("avaliador_user").format(task_id=task["id"], practice=task["practice"], task_text=task["text"],
                                           task_name=task["name_pt"], criteria=crit, chunks=chunks)


class LLM:
    name = "base"
    batch_native = False  # True: avalia várias tarefas numa só chamada (menos requisições = cabe na cota gratuita)
    exhausted = False     # True quando a cota de todos os modelos acabou

    def chat_json(self, system: str, user: str, schema: dict) -> dict:  # pragma: no cover - implementado nos provedores
        raise NotImplementedError

    # 1) Avaliador: tarefa + critérios + trechos -> status por critério e citação literal
    def evaluate(self, task: dict, hits: list) -> dict:
        return self.chat_json(prompt("avaliador"), _task_block(task, hits), schemas.EVALUATION)

    def evaluate_batch(self, items: list[tuple[dict, list]]) -> dict[str, dict]:
        """Várias tarefas numa chamada. Devolve {task_id: resultado}; tarefas que a IA esquecer ficam de fora."""
        if not self.batch_native or len(items) == 1:
            return {t["id"]: self.evaluate(t, h) for t, h in items}
        user = "\n\n=====\n\n".join(_task_block(t, h) for t, h in items)
        raw = self.chat_json(prompt("avaliador") + BATCH_RULE, user, schemas.EVALUATION_BATCH)
        wanted = {t["id"] for t, _ in items}
        return {r["task_id"]: r for r in raw.get("tasks", []) if isinstance(r, dict) and r.get("task_id") in wanted}

    # 2) Entrevistador: lacunas -> perguntas de aprofundamento + artefato pedido
    def interview(self, task: dict, gaps: list[dict], asked: list[str]) -> dict:
        crit = "\n".join(f"- {c['id']}: {c['text']} (evidência esperada: {c['evidence']})" for c in gaps)
        user = (f"TAREFA {task['id']}: {task['text']}\nNome: {task['name_pt']}\n\nCRITÉRIOS NÃO COMPROVADOS:\n{crit}\n\n"
                f"PERGUNTAS JÁ FEITAS:\n" + ("\n".join(asked) or "(nenhuma)"))
        return self.chat_json(prompt("entrevistador"), user, schemas.INTERVIEW)

    # 3) Interpretação da resposta (declaração verbal)
    def interpret(self, task: dict, criteria: list[dict], question: str, answer: str,
                  history: list[dict] | None = None, artifact: str = "") -> dict:
        crit = "\n".join(f"- {c['id']}: {c['text']}" for c in criteria)
        conv = "\n".join(f"{'ENTREVISTADO' if m['role'] == 'user' else 'ASSISTENTE'}: {m['text']}" for m in (history or [])[-8:])
        user = (f"TAREFA {task['id']}: {task['name_pt']}\nCRITÉRIOS:\n{crit}\n\nPERGUNTA: {question}\nARTEFATO: {artifact or '(não informado)'}\n\n"
                + (f"CONVERSA ATÉ AQUI:\n{conv}\n\n" if conv else "") + f"ÚLTIMA MENSAGEM DO ENTREVISTADO: {answer}")
        return self.chat_json(prompt("interpretador"), user, schemas.INTERPRET)

    # 4) Relatório: redige texto a partir de números já calculados
    def narrative(self, facts: dict) -> dict:
        return self.chat_json(prompt("relatorio"), json.dumps(facts, ensure_ascii=False, indent=1), schemas.NARRATIVE)


_shared = None


def get_llm() -> LLM:
    from .. import config
    p = config.LLM_PROVIDER.lower()
    if p == "ollama":
        from .ollama import OllamaLLM
        return OllamaLLM()
    if p in ("openai", "openai_compat", "lmstudio", "vllm"):
        from .openai_compat import OpenAICompatLLM
        global _shared
        key = (config.LLM_MODEL, tuple(config.LLM_FALLBACK_MODELS), config.OPENAI_BASE_URL)
        if _shared is None or _shared[0] != key:  # uma instância só: lembra modelos sem cota ou sobrecarregados
            _shared = (key, OpenAICompatLLM())
        return _shared[1]
    from .mock import MockLLM
    return MockLLM()
