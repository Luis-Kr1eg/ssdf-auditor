import re
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import config
from ..db import get_db
from ..ingestion.chunking import chunk
from ..ingestion.extract import UnsupportedFile, extract
from ..models import Assessment, Chunk, Document
from .deps import assessment_or_404

router = APIRouter(prefix="/api")
CLASSES = {"documento", "artefato", "registro"}


def ingest(db: Session, a: Assessment, filename: str, data: bytes, evidence_class: str | None = None) -> Document:
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"Arquivo maior que {config.MAX_UPLOAD_MB} MB")
    safe = re.sub(r"[^\w.\-]+", "_", Path(filename).name)[:200] or "arquivo"
    try:
        parser, suggested, meta, pages = extract(safe, data)
    except UnsupportedFile as e:
        raise HTTPException(415, str(e))
    except Exception as e:
        raise HTTPException(422, f"Não foi possível ler {safe}: {e}")
    doc = Document(assessment_id=a.id, filename=safe, parser=parser,
                   evidence_class=evidence_class if evidence_class in CLASSES else suggested, meta=meta)
    db.add(doc)
    db.flush()
    parts = chunk(pages)
    for i, (page, text) in enumerate(parts):
        db.add(Chunk(document_id=doc.id, idx=i, page=page, text=text))
    doc.meta = {**meta, "chunks": len(parts), "chars": sum(len(t) for _, t in parts)}
    dest = config.UPLOAD_DIR / str(a.id)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f"{doc.id}_{safe}").write_bytes(data)
    db.commit()
    return doc


def _out(d: Document):
    return {"id": d.id, "filename": d.filename, "parser": d.parser, "evidence_class": d.evidence_class, "meta": d.meta,
            "created_at": d.created_at.isoformat()}


@router.post("/assessments/{aid}/documents")
async def upload(file: UploadFile = File(...), evidence_class: str = Form(""), a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    return _out(ingest(db, a, file.filename or "arquivo", await file.read(), evidence_class or None))


@router.post("/assessments/{aid}/samples")
def load_samples(a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    """Carrega os documentos FICTÍCIOS de samples/ para demonstração."""
    have = {d.filename for d in a.documents}
    out = []
    for p in sorted(config.SAMPLES_DIR.glob("*")):
        if p.is_file() and not p.name.startswith(".") and p.name.lower() != "readme.md" and p.name not in have:
            out.append(_out(ingest(db, a, p.name, p.read_bytes())))
    return out


@router.get("/assessments/{aid}/documents")
def list_docs(a: Assessment = Depends(assessment_or_404)):
    return [_out(d) for d in a.documents]




@router.patch("/assessments/{aid}/documents/{doc_id}")
def set_class(doc_id: int, body: dict, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d or d.assessment_id != a.id:
        raise HTTPException(404, "Documento não encontrado")
    if body.get("evidence_class") not in CLASSES:
        raise HTTPException(400, f"evidence_class deve ser um de {sorted(CLASSES)}")
    d.evidence_class = body["evidence_class"]
    db.commit()
    return _out(d)


@router.delete("/assessments/{aid}/documents/{doc_id}")
def delete_doc(doc_id: int, a: Assessment = Depends(assessment_or_404), db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d or d.assessment_id != a.id:
        raise HTTPException(404, "Documento não encontrado")
    for f in (config.UPLOAD_DIR / str(a.id)).glob(f"{d.id}_*"):
        f.unlink(missing_ok=True)
    db.delete(d)
    db.commit()
    return {"ok": True}
