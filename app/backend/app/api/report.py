import re
from urllib.parse import quote

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Assessment, TaskResult
from ..reporting import laudo, report
from ..scoring import scoring
from .deps import assessment_or_404

router = APIRouter(prefix="/api/assessments/{aid}")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/score")
def score(a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    return scoring.compute(db.scalars(select(TaskResult).where(TaskResult.assessment_id == a.id)).all(), a.org_name)


@router.get("/report")
def get_report(narrative: bool = True, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    return report.build(db, a.id, narrative)


@router.get("/report.xlsx")
def get_laudo(equipe: str = "", data: str = "", a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    """Laudo no formato da planilha de auditoria (Checklist + gráficos + detalhe por critério)."""
    body = laudo.build_xlsx(db, a.id, equipe.strip()[:300] or None, data.strip()[:20] or None)
    name = "laudo_ssdf_" + (re.sub(r"[^\w\-]+", "_", a.org_name).strip("_")[:60] or str(a.id)) + ".xlsx"
    return Response(body, media_type=XLSX,
                    headers={"Content-Disposition": f"attachment; filename=\"laudo_ssdf.xlsx\"; filename*=UTF-8''{quote(name)}"})
