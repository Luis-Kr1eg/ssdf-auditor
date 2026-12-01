import time

from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)


def _setup():
    a = c.post("/api/assessments", json={"org_name": "ACME"}).json()
    assert len(c.post(f"/api/assessments/{a['id']}/samples").json()) == 6
    c.post(f"/api/assessments/{a['id']}/analysis")
    for _ in range(200):
        if not c.get(f"/api/assessments/{a['id']}/analysis").json()["running"]:
            break
        time.sleep(0.05)
    return a["id"]


def test_fluxo_completo():
    aid = _setup()
    tasks = c.get(f"/api/assessments/{aid}/tasks").json()
    assert len(tasks) == 42 and all(t["analyzed"] for t in tasks)
    # toda citação aceita existe no documento
    for t in tasks:
        for cr in t["criteria"]:
            if cr["quote_verified"]:
                assert cr["quote"] and cr["doc_name"]

    # nada conta antes de validar
    assert c.get(f"/api/assessments/{aid}/score").json()["overall"] == 0.0

    t = next(t for t in tasks if any(cr["quote_verified"] for cr in t["criteria"]))
    body = {"reviewer": "Auditora", "criteria": [{"id": cr["id"], "status": "atende", "evidence": "documento"} for cr in t["criteria"]]}
    v = c.put(f"/api/assessments/{aid}/tasks/{t['task']['id']}/validation", json=body).json()
    # critérios sem citação conferida são rebaixados para declaração (teto 50%)
    sem_cit = [cr for cr in v["criteria"] if not cr["quote_verified"]]
    assert all(cr["evidence"] == "declaracao" for cr in sem_cit)
    assert v["score"] == round(100 * (len(v["criteria"]) - 0.5 * len(sem_cit)) / len(v["criteria"]), 1)
    assert c.get(f"/api/assessments/{aid}/score").json()["overall"] > 0


def test_entrevista_grava_declaracao():
    aid = _setup()
    qs = c.post(f"/api/assessments/{aid}/interview/next").json()
    assert qs and qs[0]["artifact_requested"]
    r = c.post(f"/api/assessments/{aid}/interview/{qs[0]['id']}/answer",
               json={"answer": "Fazemos mensalmente, a equipe de AppSec é responsável e o registro fica no Confluence.", "respondent": "Dev lead"}).json()
    assert r["turn"]["answer"]
    t = next(t for t in c.get(f"/api/assessments/{aid}/tasks").json() if t["task"]["id"] == qs[0]["task_id"])
    cr = next(x for x in t["criteria"] if x["id"] == qs[0]["criterion_ids"][0])
    assert cr["declaration"] and (cr["quote_verified"] or cr["evidence_class"] == "declaracao")


def test_relatorio():
    aid = _setup()
    r = c.get(f"/api/assessments/{aid}/report").json()
    assert r["disclaimer"] and r["narrative"]["summary"] and len(r["score"]["groups"]) == 4
    assert r["gaps"] and r["gaps"][0]["missing"]
