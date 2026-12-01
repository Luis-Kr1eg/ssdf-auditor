from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import catalog
from ..analysis import evaluator
from ..db import get_db
from ..interview import planner, session
from ..models import Assessment, InterviewTurn, TaskResult
from .deps import assessment_or_404
from .documents import ingest

router = APIRouter(prefix="/api/assessments/{aid}/interview")


def _out(t: InterviewTurn, tr: TaskResult | None = None):
    task = catalog.task(t.task_id)
    out = {"id": t.id, "task_id": t.task_id, "task_name": task["name_pt"], "task_text": task["text"], "group": task["group"],
           "practice": task["practice"], "practice_name": task["practice_name_pt"], "criterion_ids": t.criterion_ids,
           "criteria": [c for c in task["criteria"] if c["id"] in t.criterion_ids], "question": t.question,
           "artifact_requested": t.artifact_requested, "answer": t.answer, "respondent": t.respondent,
           "skipped": bool(t.skipped), "attachments": t.attachments or [], "chat": t.chat or [],
           "answered_at": t.answered_at.isoformat() if t.answered_at else None}
    if tr is not None:  # situação dos critérios desta pergunta depois da resposta
        out["result"] = [{"id": c["id"], "ai_status": c.get("ai_status"), "evidence_class": c.get("evidence_class"),
                          "quote_verified": c.get("quote_verified", False), "quote": c.get("quote", ""), "doc_name": c.get("doc_name"),
                          "declared": (c.get("declaration") or {}).get("status")}
                         for c in tr.criteria if c["id"] in t.criterion_ids]
    return out


def _turn(db: Session, a: Assessment, turn_id: int) -> InterviewTurn:
    t = db.get(InterviewTurn, turn_id)
    if not t or t.assessment_id != a.id:
        raise HTTPException(404, "Pergunta não encontrada")
    return t


def _tr(db: Session, aid: int, tid: str):
    return db.scalar(select(TaskResult).where(TaskResult.assessment_id == aid, TaskResult.task_id == tid))


@router.get("")
def history(a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    turns = session.cleanup(db, a.id)
    results = db.scalars(select(TaskResult).where(TaskResult.assessment_id == a.id)).all()
    remaining = planner.gaps(results, {c for t in turns for c in t.criterion_ids})
    total = len(catalog.tasks())
    open_tasks = {t["id"] for t, _ in remaining} | {t.task_id for t in turns if not t.closed}
    by = {r.task_id: r for r in results}
    return {"turns": [_out(t, by.get(t.task_id) if t.closed and not t.skipped else None) for t in turns], "remaining_tasks": len(remaining),
            "progress": {"total": total, "done": total - len(open_tasks)},
            "remaining": [{"id": t["id"], "name": t["name_pt"], "open_criteria": len(c)} for t, c in remaining]}


@router.post("/next")
def next_q(task_id: str | None = None, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    return [_out(t) for t in session.next_questions(db, a.id, task_id)]


class Answer(BaseModel):
    answer: str
    respondent: str = ""


@router.post("/{turn_id}/answer")
def answer(turn_id: int, body: Answer, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    t = _turn(db, a, turn_id)
    if not body.answer.strip():
        raise HTTPException(400, "Resposta vazia")
    res = session.answer(db, t, body.answer.strip(), body.respondent.strip())
    return {"turn": _out(t, _tr(db, a.id, t.task_id)), **res}


class Skip(BaseModel):
    respondent: str = ""
    whole_task: bool = False


@router.post("/{turn_id}/skip")
def skip(turn_id: int, body: Skip, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    t = _turn(db, a, turn_id)
    if body.whole_task:
        n = session.skip_task(db, a.id, t.task_id, body.respondent.strip())
    else:
        session.skip(db, t, body.respondent.strip())
        n = 1
    return {"turn": _out(t), "skipped": n}


@router.post("/{turn_id}/evidence")
async def evidence(turn_id: int, files: list[UploadFile] = File(...), answer: str = Form(""), respondent: str = Form(""),
                   evidence_class: str = Form(""), a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    """Responde anexando documentos probatórios: o arquivo entra nas evidências e a tarefa é reanalisada."""
    t = _turn(db, a, turn_id)
    names = []
    for f in files:
        doc = ingest(db, a, f.filename or "arquivo", await f.read(), evidence_class or None)
        names.append(doc.filename)
    if answer.strip():  # o texto vale como declaração até a citação ser conferida
        session.answer(db, t, answer.strip(), respondent.strip(), force=True)
    session.attached(db, t, names, answer.strip(), respondent.strip())
    db.refresh(a)
    tr = evaluator.evaluate_task(db, a.id, t.task_id)  # 1 chamada à IA: confere se o documento comprova os critérios
    reply = session.evidence_reply(db, t, tr, names)
    return {"turn": _out(t, tr), "provider": tr.ai_provider, "reply": reply}
