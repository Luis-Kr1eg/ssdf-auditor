from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import catalog
from ..analysis import evaluator
from ..db import get_db
from ..models import Assessment, TaskResult
from ..scoring.scoring import task_score
from .deps import assessment_or_404

router = APIRouter(prefix="/api/assessments/{aid}")


@router.post("/analysis")
def run(a: Assessment = Depends(assessment_or_404)):
    if not a.documents:
        raise HTTPException(400, "Anexe ao menos um documento antes de analisar")
    started = evaluator.start(a.id)
    return {"started": started, **evaluator.PROGRESS[a.id]}


@router.get("/analysis")
def progress(a: Assessment = Depends(assessment_or_404)):
    return evaluator.PROGRESS.get(a.id, {"running": False, "done": 0, "total": 0, "current": None, "error": None})


@router.post("/analysis/tasks/{tid}")
def run_one(tid: str, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    if tid not in catalog.tasks():
        raise HTTPException(404, "Tarefa não existe no catálogo")
    return _out(evaluator.evaluate_task(db, a.id, tid))


def _out(tr: TaskResult | None, tid: str | None = None):
    t = catalog.task(tr.task_id if tr else tid)
    base = {"task": {k: t[k] for k in ("id", "text", "name_pt", "group", "group_name", "practice", "practice_name", "practice_name_pt", "examples", "expected_evidence", "criteria")}}
    if tr is None:
        return {**base, "analyzed": False, "status": "not_analyzed", "score": 0.0}
    return {**base, "analyzed": True, "ai_status": tr.ai_status, "ai_summary": tr.ai_summary, "ai_confidence": tr.ai_confidence,
            "ai_provider": tr.ai_provider, "discarded_quotes": tr.discarded_quotes, "criteria": tr.criteria, "status": tr.status,
            "na": tr.na, "reviewer": tr.reviewer, "note": tr.note, "validated_at": tr.validated_at.isoformat() if tr.validated_at else None,
            "score": task_score(tr), "projected": task_score(tr, use_ai=True)}


@router.get("/tasks")
def list_tasks(a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    by = {r.task_id: r for r in db.scalars(select(TaskResult).where(TaskResult.assessment_id == a.id)).all()}
    return [_out(by.get(tid), tid) for tid in catalog.tasks()]


class CriterionDecision(BaseModel):
    id: str
    status: Literal["atende", "parcial", "nao"]
    evidence: Literal["documento", "artefato", "registro", "registro_incompleto", "declaracao", "nenhuma"]


class Validation(BaseModel):
    reviewer: str
    criteria: list[CriterionDecision] = []
    na: bool = False
    note: str = ""


@router.put("/tasks/{tid}/validation")
def validate(tid: str, body: Validation, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    """O profissional confere e decide. Só a partir daqui a tarefa conta na nota."""
    if tid not in catalog.tasks():
        raise HTTPException(404, "Tarefa não existe no catálogo")
    if not body.reviewer.strip():
        raise HTTPException(400, "Informe o nome de quem valida")
    tr = db.scalar(select(TaskResult).where(TaskResult.assessment_id == a.id, TaskResult.task_id == tid))
    if tr is None:
        task = catalog.task(tid)
        tr = TaskResult(assessment_id=a.id, task_id=tid, ai_status="ausente", ai_provider="manual", criteria=[
            {"id": c["id"], "text": c["text"], "expected": c["evidence"], "ai_status": "nao", "quote": "", "quote_verified": False,
             "evidence_class": "nenhuma", "status": "nao", "evidence": "nenhuma"} for c in task["criteria"]])
        db.add(tr)
    dec = {d.id: d for d in body.criteria}
    new = []
    for c in tr.criteria:
        c = dict(c)
        if c["id"] in dec:
            d = dec[c["id"]]
            ev = d.evidence
            if ev in ("documento", "artefato", "registro") and not c.get("quote_verified"):
                ev = "declaracao"  # sem citação conferida não há evidência documental: rebaixa para declaração
            c["status"], c["evidence"] = d.status, ev
        new.append(c)
    tr.criteria, tr.na, tr.note, tr.reviewer = new, body.na, body.note, body.reviewer.strip()
    tr.status, tr.validated_at = "validated", datetime.now(timezone.utc)
    db.commit()
    return _out(tr)


@router.delete("/tasks/{tid}/validation")
def unvalidate(tid: str, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    tr = db.scalar(select(TaskResult).where(TaskResult.assessment_id == a.id, TaskResult.task_id == tid))
    if tr:
        tr.status, tr.validated_at = "pending", None
        db.commit()
    return _out(tr, tid)
