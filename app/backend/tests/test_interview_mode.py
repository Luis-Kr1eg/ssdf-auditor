"""Modo entrevista do zero (sem análise prévia): responder, pular e anexar evidência."""
from fastapi.testclient import TestClient

from app import catalog
from app.main import app

c = TestClient(app)


def _new():
    return c.post("/api/assessments", json={"org_name": "Entrevista"}).json()["id"]


def test_entrevista_sem_analise_comeca_pela_primeira_tarefa():
    aid = _new()
    h = c.get(f"/api/assessments/{aid}/interview").json()
    assert h["progress"] == {"total": 42, "done": 0}
    qs = c.post(f"/api/assessments/{aid}/interview/next").json()
    first = next(iter(catalog.tasks()))
    assert qs and all(q["task_id"] == first for q in qs)
    # as perguntas cobrem todos os critérios da tarefa
    assert {i for q in qs for i in q["criterion_ids"]} == {cr["id"] for cr in catalog.task(first)["criteria"]}


def test_pular_pergunta_e_tarefa():
    aid = _new()
    qs = c.post(f"/api/assessments/{aid}/interview/next").json()
    r = c.post(f"/api/assessments/{aid}/interview/{qs[0]['id']}/skip", json={"respondent": "Ana"}).json()
    assert r["turn"]["skipped"]
    # pular a tarefa inteira fecha as perguntas restantes e avança para a próxima tarefa
    c.post(f"/api/assessments/{aid}/interview/{qs[1]['id']}/skip", json={"whole_task": True})
    nxt = c.post(f"/api/assessments/{aid}/interview/next").json()
    assert nxt and nxt[0]["task_id"] != qs[0]["task_id"]
    h = c.get(f"/api/assessments/{aid}/interview").json()
    assert h["progress"]["done"] == 1
    t = next(t for t in c.get(f"/api/assessments/{aid}/tasks").json() if t["task"]["id"] == qs[0]["task_id"])
    assert t["analyzed"] and t["ai_status"] == "ausente"


def test_anexar_evidencia_reanalisa_a_tarefa():
    aid = _new()
    qs = c.post(f"/api/assessments/{aid}/interview/next").json()
    q = qs[0]
    crit = catalog.task(q["task_id"])["criteria"][0]["text"]
    doc = f"Política de desenvolvimento seguro, versão 2.0, aprovada em 10/02/2026.\n{crit}\nResponsável: Comitê de Segurança."
    r = c.post(f"/api/assessments/{aid}/interview/{q['id']}/evidence",
               files=[("files", ("politica.txt", doc.encode("utf-8"), "text/plain"))],
               data={"answer": "Segue a política aprovada.", "respondent": "Ana"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["turn"]["attachments"] == ["politica.txt"] and body["turn"]["answer"]
    assert any(d["filename"] == "politica.txt" for d in c.get(f"/api/assessments/{aid}/documents").json())
    res = {x["id"]: x for x in body["turn"]["result"]}
    assert res[q["criterion_ids"][0]]["quote_verified"]
