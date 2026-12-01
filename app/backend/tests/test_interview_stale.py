"""Perguntas geradas antes da análise não podem perguntar o que os documentos já comprovaram; nem repetir critério."""
import time

from fastapi.testclient import TestClient

from app import catalog
from app.interview import session
from app.llm.mock import MockLLM
from app.main import app

c = TestClient(app)


def _analyze(aid):
    c.post(f"/api/assessments/{aid}/analysis")
    for _ in range(200):
        if not c.get(f"/api/assessments/{aid}/analysis").json()["running"]:
            break
        time.sleep(0.05)


def test_pergunta_velha_some_quando_o_documento_comprova():
    aid = c.post("/api/assessments", json={"org_name": "Antes da análise"}).json()["id"]
    c.post(f"/api/assessments/{aid}/samples")
    for _ in range(4):  # entrevista começada ANTES da análise: gera perguntas de várias tarefas
        qs = c.post(f"/api/assessments/{aid}/interview/next").json()
        c.post(f"/api/assessments/{aid}/interview/{qs[0]['id']}/skip", json={"whole_task": True})
    c.post(f"/api/assessments/{aid}/interview/next")
    _analyze(aid)
    proven = {cr["id"] for t in c.get(f"/api/assessments/{aid}/tasks").json() for cr in t["criteria"]
              if cr["quote_verified"] and cr["ai_status"] == "atende"}
    assert proven
    h = c.get(f"/api/assessments/{aid}/interview").json()
    open_ids = {i for t in h["turns"] if not t["answer"] and not t["skipped"] for i in t["criterion_ids"]}
    assert not open_ids & proven
    nxt = c.post(f"/api/assessments/{aid}/interview/next").json()
    assert not {i for q in nxt for i in q["criterion_ids"]} & proven


def test_ia_repetindo_criterio_nao_gera_pergunta_duplicada(monkeypatch):
    first = next(iter(catalog.tasks()))
    ids = [cr["id"] for cr in catalog.task(first)["criteria"]]

    class Repete(MockLLM):
        def interview(self, task, gaps, asked):
            return {"questions": [{"question": "q1", "criterion_ids": ids[:2], "artifact": "a"},
                                  {"question": "q2", "criterion_ids": ids[:1] + ids[2:], "artifact": "a"},
                                  {"question": "q3", "criterion_ids": ids[:2], "artifact": "a"}]}

    monkeypatch.setattr(session, "get_llm", lambda: Repete())
    aid = c.post("/api/assessments", json={"org_name": "Duplicadas"}).json()["id"]
    qs = c.post(f"/api/assessments/{aid}/interview/next").json()
    all_ids = [i for q in qs for i in q["criterion_ids"]]
    assert sorted(all_ids) == sorted(ids) and len(qs) == 2  # q3 era repetida inteira: descartada
