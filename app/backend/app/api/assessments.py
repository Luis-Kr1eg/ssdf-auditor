import shutil

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import delete as sa_delete
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import catalog, config
from ..db import get_db
from ..models import Assessment, InterviewTurn, TaskResult
from .deps import assessment_or_404

router = APIRouter(prefix="/api")


class NewAssessment(BaseModel):
    org_name: str
    scope: str = ""


def _out(a: Assessment):
    return {"id": a.id, "org_name": a.org_name, "scope": a.scope, "created_at": a.created_at.isoformat(), "documents": len(a.documents)}


@router.get("/health")
def health():
    return {"ok": True, "llm_provider": config.LLM_PROVIDER, "llm_model": config.LLM_MODEL if config.LLM_PROVIDER != "mock" else None,
            "catalog": catalog.load()["meta"]}


@router.get("/catalog")
def get_catalog():
    c = catalog.load()
    return {"meta": c["meta"], "groups": c["groups"], "tasks": c["tasks"]}


@router.post("/assessments")
def create(body: NewAssessment, db: Session = Depends(get_db)):
    a = Assessment(org_name=body.org_name.strip() or "Organização", scope=body.scope)
    db.add(a)
    db.commit()
    return _out(a)


@router.get("/assessments")
def list_all(db: Session = Depends(get_db)):
    return [_out(a) for a in db.scalars(select(Assessment).order_by(Assessment.id.desc())).all()]


@router.get("/assessments/{aid}")
def get_one(a: Assessment = Depends(assessment_or_404)):
    return _out(a)


@router.delete("/assessments/{aid}")
def delete(a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    """Apaga a avaliação com tudo dela: resultados, entrevista, documentos e os arquivos enviados.
    (No SQLite as chaves estrangeiras não apagam em cascata sozinhas, então os filhos são apagados aqui.)"""
    db.execute(sa_delete(TaskResult).where(TaskResult.assessment_id == a.id))
    db.execute(sa_delete(InterviewTurn).where(InterviewTurn.assessment_id == a.id))
    aid = a.id
    db.delete(a)
    db.commit()
    shutil.rmtree(config.UPLOAD_DIR / str(aid), ignore_errors=True)
    return {"ok": True}


def purge_orphans(db: Session):
    """Remove restos de avaliações apagadas por versões anteriores (resultados e entrevistas sem avaliação)."""
    alive = select(Assessment.id)
    db.execute(sa_delete(TaskResult).where(TaskResult.assessment_id.not_in(alive)))
    db.execute(sa_delete(InterviewTurn).where(InterviewTurn.assessment_id.not_in(alive)))
    db.commit()
