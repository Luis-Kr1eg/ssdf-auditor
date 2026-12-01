"""Lotes de tarefas por chamada e queda rápida quando a cota diária acaba."""
from app import catalog, config
from app.analysis import evaluator
from app.llm._http import QuotaExceeded
from app.llm.base import LLM
from app.llm.mock import MockLLM
from app.llm.openai_compat import OpenAICompatLLM


class FakeBatchLLM(LLM):
    """Responde como o mock, mas em lote; esgota a cota depois de `limit` chamadas."""
    batch_native = True
    name = "fake"

    def __init__(self, limit=99):
        self.calls, self.limit, self.exhausted = 0, limit, False

    def evaluate_batch(self, items):
        self.calls += 1
        if self.calls > self.limit:
            self.exhausted = True
            raise QuotaExceeded("cota")
        return {t["id"]: MockLLM().evaluate(t, h) for t, h in items}


def _run(monkeypatch, llm, batch=6):
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    aid = c.post("/api/assessments", json={"org_name": "Lote"}).json()["id"]
    c.post(f"/api/assessments/{aid}/samples")
    monkeypatch.setattr(config, "LLM_BATCH_SIZE", batch)
    monkeypatch.setattr(evaluator, "get_llm", lambda: llm)
    evaluator.run_all(aid)
    return c, aid


def test_lote_reduz_chamadas(monkeypatch):
    llm = FakeBatchLLM()
    c, aid = _run(monkeypatch, llm)
    assert llm.calls == 7  # 42 tarefas / 6 por chamada
    prog = evaluator.PROGRESS[aid]
    assert prog["done"] == 42 and not prog["fallback"] and not prog["warning"]
    assert all(t["analyzed"] for t in c.get(f"/api/assessments/{aid}/tasks").json())


def test_cota_esgotada_cai_para_mock_sem_travar(monkeypatch):
    llm = FakeBatchLLM(limit=2)
    c, aid = _run(monkeypatch, llm)
    prog = evaluator.PROGRESS[aid]
    assert prog["done"] == 42 and prog["fallback"] == 42 - 12 and "cota" in prog["warning"]
    provs = {t["ai_provider"] for t in c.get(f"/api/assessments/{aid}/tasks").json()}
    assert any(p.startswith("mock (falha") for p in provs)


def test_troca_de_modelo_quando_a_cota_acaba(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODEL", "a")
    monkeypatch.setattr(config, "LLM_FALLBACK_MODELS", ["b"])
    llm = OpenAICompatLLM()
    seen = []

    def fake_call(model, *a):
        seen.append(model)
        if model == "a":
            raise QuotaExceeded("a")
        return {"ok": True}

    monkeypatch.setattr(llm, "_call", fake_call)
    assert llm.chat_json("s", "u", {}) == {"ok": True}
    assert llm.chat_json("s", "u", {}) == {"ok": True}
    assert seen == ["a", "b", "b"] and llm.name == "openai:b" and not llm.exhausted


def test_modelo_sobrecarregado_passa_para_o_proximo_sem_insistir(monkeypatch):
    import httpx
    monkeypatch.setattr(config, "LLM_MODEL", "a")
    monkeypatch.setattr(config, "LLM_FALLBACK_MODELS", ["b"])
    llm = OpenAICompatLLM()
    seen = []

    def fake_call(model, system, user, schema, retries=None):
        seen.append((model, retries))
        if model == "a":
            req = httpx.Request("POST", "http://x")
            raise httpx.HTTPStatusError("503", request=req, response=httpx.Response(503, request=req))
        return {"ok": True}

    monkeypatch.setattr(llm, "_call", fake_call)
    assert llm.chat_json("s", "u", {}) == {"ok": True}
    assert seen == [("a", 0), ("b", 0)]  # sem novas tentativas no modelo sobrecarregado
    llm.chat_json("s", "u", {})
    assert seen[-1] == ("b", 0) and llm.name == "openai:b"  # começa pelo modelo que respondeu


def test_lote_monta_um_prompt_com_todas_as_tarefas():
    got = {}

    class Capture(LLM):
        batch_native = True

        def chat_json(self, system, user, schema):
            got["user"], got["schema"] = user, schema
            return {"tasks": [{"task_id": tid, "criteria": []} for tid in ids]}

    ids = list(catalog.tasks())[:3]
    out = Capture().evaluate_batch([(catalog.task(t), []) for t in ids])
    assert set(out) == set(ids) and all(f"TAREFA {t}" in got["user"] for t in ids)
    assert "tasks" in got["schema"]["properties"]
