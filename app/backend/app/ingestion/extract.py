"""Extração de texto. Devolve (parser, evidence_class sugerida, meta, [(página, texto)])."""
import io
import json
from pathlib import PurePath

import yaml

from .parsers import pipeline_yaml, sarif, sbom

import re
RECORD_NAME = re.compile(r"registro|log|ata_|relatorio|report|resultado|evidencia|export")
SUPPORTED = (".pdf", ".docx", ".xlsx", ".txt", ".md", ".csv", ".log", ".json", ".sarif", ".yml", ".yaml")


class UnsupportedFile(ValueError):
    pass


def _pdf(data: bytes):
    from pypdf import PdfReader
    return [(i + 1, p.extract_text() or "") for i, p in enumerate(PdfReader(io.BytesIO(data)).pages)]


def _docx(data: bytes):
    import docx
    d = docx.Document(io.BytesIO(data))
    parts = [p.text for p in d.paragraphs if p.text.strip()]
    for t in d.tables:
        for r in t.rows:
            parts.append(" | ".join(c.text.strip() for c in r.cells))
    return [(None, "\n".join(parts))]


def _xlsx(data: bytes):
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    pages = []
    for i, ws in enumerate(wb.worksheets, 1):
        rows = [" | ".join(str(c) for c in r if c is not None) for r in ws.iter_rows(values_only=True)]
        pages.append((i, f"Planilha {ws.title}\n" + "\n".join(r for r in rows if r)))
    return pages


def _text(data: bytes) -> str:
    for enc in ("utf-8", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "ignore")


def extract(filename: str, data: bytes):
    ext = PurePath(filename.lower()).suffix
    name = filename.lower()
    if ext not in SUPPORTED:
        raise UnsupportedFile(f"Formato não suportado: {ext or 'sem extensão'}. Use {', '.join(SUPPORTED)}")
    if ext == ".pdf":
        return "pdf", "documento", {}, _pdf(data)
    if ext == ".docx":
        return "docx", "documento", {}, _docx(data)
    if ext == ".xlsx":
        return "xlsx", "documento", {}, _xlsx(data)
    raw = _text(data)
    if ext in (".json", ".sarif"):
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            return "txt", "documento", {}, [(None, raw)]
        if sarif.is_sarif(obj):
            meta, text = sarif.parse(obj)
            return "sarif", "registro", meta, [(None, text)]
        if sbom.is_sbom(obj):
            meta, text = sbom.parse(obj)
            return "sbom", "artefato", meta, [(None, text)]
        return "json", "artefato", {}, [(None, raw)]
    if ext in (".yml", ".yaml"):
        try:
            obj = yaml.safe_load(raw)
        except yaml.YAMLError:
            obj = None
        if isinstance(obj, dict) and pipeline_yaml.is_pipeline(obj, name):
            meta, text = pipeline_yaml.parse(obj, name)
            return "pipeline", "artefato", meta, [(None, text + "\n\nConteúdo original:\n" + raw)]
        return "yaml", "artefato", {}, [(None, raw)]
    is_record = ext == ".log" or bool(RECORD_NAME.search(name))
    return "txt", ("registro" if is_record else "documento"), {}, [(None, raw)]
