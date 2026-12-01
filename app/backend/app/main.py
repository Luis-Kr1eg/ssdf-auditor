"""API do auditor-ssdf. IA só sugere; o código confere a citação e calcula a nota; o humano valida."""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .api import analysis, assessments, documents, interview, report
from .db import Base, SessionLocal, add_missing_columns, engine

logging.basicConfig(level=logging.INFO)
Base.metadata.create_all(engine)
add_missing_columns()
with SessionLocal() as _db:
    assessments.purge_orphans(_db)
config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="auditor-ssdf", version="0.1.0", description="Autoavaliação NIST SP 800-218 (SSDF) v1.1 assistida por IA")
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])
for r in (assessments, documents, analysis, interview, report):
    app.include_router(r.router)
