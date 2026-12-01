"""Apagar avaliação remove tudo; uma avaliação nova não herda resultados antigos."""
import time

from fastapi.testclient import TestClient

from app import config
from app.main import app

c = TestClient(app)


def test_apagar_remove_resultados_entrevista_e_arquivos():
    aid = c.post("/api/assessments", json={"org_name": "Apagar"}).json()["id"]
    c.post(f"/api/assessments/{aid}/samples")
    c.post(f"/api/assessments/{aid}/analysis")
    for _ in range(200):
        if not c.get(f"/api/assessments/{aid}/analysis").json()["running"]:
            break
        time.sleep(0.05)
    c.post(f"/api/assessments/{aid}/interview/next")
    assert (config.UPLOAD_DIR / str(aid)).exists()

    assert c.delete(f"/api/assessments/{aid}").json()["ok"]
    assert not (config.UPLOAD_DIR / str(aid)).exists()
    from app.db import SessionLocal
    from app.models import InterviewTurn, TaskResult
    with SessionLocal() as db:
        assert not db.query(TaskResult).filter_by(assessment_id=aid).count()
        assert not db.query(InterviewTurn).filter_by(assessment_id=aid).count()
