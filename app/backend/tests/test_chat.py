"""Chat da entrevista: cumprimento e dúvida recebem resposta da assistente sem registrar nada; resposta de verdade registra."""
from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)


def _start():
    aid = c.post("/api/assessments", json={"org_name": "Chat"}).json()["id"]
    q = c.post(f"/api/assessments/{aid}/interview/next").json()[0]
    return aid, q


def _task(aid, tid):
    return next(t for t in c.get(f"/api/assessments/{aid}/tasks").json() if t["task"]["id"] == tid)


def test_oi_responde_e_nao_registra():
    aid, q = _start()
    r = c.post(f"/api/assessments/{aid}/interview/{q['id']}/answer", json={"answer": "oi"}).json()
    assert r["intent"] == "conversa" and r["reply"]
    assert r["turn"]["answer"] is None  # a pergunta continua aberta
    assert [m["role"] for m in r["turn"]["chat"]] == ["user", "assistant"]
    assert not _task(aid, q["task_id"])["analyzed"]  # nada foi registrado na tarefa


def test_duvida_explica_e_continua_aberta():
    aid, q = _start()
    r = c.post(f"/api/assessments/{aid}/interview/{q['id']}/answer", json={"answer": "não entendi, pode explicar?"}).json()
    assert r["intent"] == "duvida" and "exemplo" in r["reply"].lower() and r["turn"]["answer"] is None


def test_resposta_registra_com_mensagem_amigavel():
    aid, q = _start()
    c.post(f"/api/assessments/{aid}/interview/{q['id']}/answer", json={"answer": "oi"})
    r = c.post(f"/api/assessments/{aid}/interview/{q['id']}/answer",
               json={"answer": "Não temos isso documentado ainda.", "respondent": "Ana"}).json()
    assert r["intent"] == "resposta" and "plano de ação" in r["reply"]
    assert r["turn"]["answer"] and len(r["turn"]["chat"]) == 4
    t = _task(aid, q["task_id"])
    assert all(cr["ai_status"] == "nao" for cr in t["criteria"] if cr["id"] in q["criterion_ids"])


def test_anexo_recebe_resposta_da_assistente():
    from app import catalog
    aid, q = _start()
    crit = catalog.task(q["task_id"])["criteria"][0]["text"]
    r = c.post(f"/api/assessments/{aid}/interview/{q['id']}/evidence",
               files=[("files", ("politica.txt", f"Política aprovada em 10/02/2026.\n{crit}".encode(), "text/plain"))]).json()
    assert r["reply"].startswith("Recebi politica.txt")
    assert r["turn"]["chat"][-1]["role"] == "assistant"
