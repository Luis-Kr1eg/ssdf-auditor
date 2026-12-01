from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Assessment


def assessment_or_404(aid: int, db: Session = Depends(get_db)) -> Assessment:
    a = db.get(Assessment, aid)
    if not a:
        raise HTTPException(404, "Avaliação não encontrada")
    return a
