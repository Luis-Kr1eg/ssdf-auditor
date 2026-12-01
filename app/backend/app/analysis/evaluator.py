"""Orquestra a análise: tarefa -> busca TF-IDF -> IA -> conferência da citação -> tipo de evidência -> resultado sugerido."""
import logging
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import catalog, config
from ..db import SessionLocal
from ..llm._http import QuotaExceeded
from ..llm.base import get_llm
from ..llm.mock import MockLLM
from ..models import Chunk, Document, TaskResult
from ..rag.retrieval import Index, task_query
from . import citation_check, evidence_type

log = logging.getLogger(__name__)
PROGRESS: dict[int, dict] = {}
VALID_C = {"atende", "parcial", "nao"}


def build_index(db: Session, assessment_id: int) -> Index:
    chunks = db.scalars(select(Chunk).join(Document).where(Document.assessment_id == assessment_id)
                        .options(selectinload(Chunk.document))).all()
    return Index(chunks)


def _clean(raw: dict, task: dict) -> dict:
    """Garante o formato mesmo que a IA erre: um item por critério do catálogo, status válidos."""
    by_id = {c.get("id"): c for c in raw.get("criteria", []) if isinstance(c, dict)}
    crit = []
    for c in task["criteria"]:
        r = by_id.get(c["id"], {})
        st = r.get("status") if r.get("status") in VALID_C else "nao"
        try:
            cid = int(r.get("chunk_id") or 0)
        except (TypeError, ValueError):
            cid = 0
        crit.append({"id": c["id"], "status": st, "quote": str(r.get("quote") or "").strip(), "chunk_id": cid})
    try:
        conf = max(0.0, min(1.0, float(raw.get("confidence", 0.5))))
    except (TypeError, ValueError):
        conf = 0.5
    return {"summary": str(raw.get("summary", ""))[:1000], "confidence": conf, "criteria": crit}


def _hits(index: Index, task: dict) -> list:
    return index.search(task_query(task), k=config.TOP_K, prefer=task["expected_evidence"])


def evaluate_task(db: Session, assessment_id: int, tid: str, index: Index | None = None, llm=None) -> TaskResult:
    task = catalog.task(tid)
    index = index or build_index(db, assessment_id)
    llm = llm or get_llm()
    hits = _hits(index, task)
    provider = llm.name
    try:
        if llm.exhausted:
            raise QuotaExceeded("cota esgotada")
        raw = llm.evaluate(task, hits)
        provider = llm.name
    except Exception as e:  # IA fora do ar ou resposta inválida: cai para o modo sem IA nesta tarefa
        log.warning("IA falhou em %s: %s", tid, e)
        raw, provider = MockLLM().evaluate(task, hits), _fallback_name(llm, e)
    return _apply(db, assessment_id, task, hits, index, raw, provider)


def _fallback_name(llm, e: Exception) -> str:
    why = "cota esgotada" if isinstance(e, QuotaExceeded) else type(e).__name__
    return f"mock (falha em {llm.name}: {why})"[:40]


def _apply(db: Session, assessment_id: int, task: dict, hits: list, index: Index, raw: dict, provider: str) -> TaskResult:
    tid = task["id"]
    res = _clean(raw, task)

    hit_ids = {h.chunk_id for h in hits}
    chunks_by_id = {c.id: c for c in index.chunks if c.id in hit_ids}  # a IA só viu estes trechos
    tr = db.scalar(select(TaskResult).where(TaskResult.assessment_id == assessment_id, TaskResult.task_id == tid))
    old = {c["id"]: c for c in (tr.criteria if tr else [])}
    discarded, criteria = 0, []
    crit_meta = {c["id"]: c for c in task["criteria"]}
    for c in res["criteria"]:
        item = {"id": c["id"], "text": crit_meta[c["id"]]["text"], "expected": crit_meta[c["id"]]["evidence"],
                "ai_status": c["status"], "quote": "", "chunk_id": None, "doc_id": None, "doc_name": None, "page": None,
                "quote_verified": False, "evidence_class": "nenhuma", "has_date": False, "has_result": False,
                "context": None, "declaration": old.get(c["id"], {}).get("declaration")}
        if c["status"] != "nao" or c["quote"]:
            found = citation_check.verify(c["quote"], c["chunk_id"], chunks_by_id)
            if found is None:
                if c["status"] != "nao":
                    discarded += 1
                item["ai_status"] = "nao"
                item["discarded_quote"] = c["quote"][:500] if c["quote"] else "(sem citação)"
            else:
                ch = chunks_by_id[found]
                ev = evidence_type.classify(ch.document.evidence_class, ch.text, ch.document.meta)
                item.update(quote=c["quote"], chunk_id=found, doc_id=ch.document.id, doc_name=ch.document.filename,
                            page=ch.page, quote_verified=True, context=citation_check.context(c["quote"], ch.text), **ev)
                # o critério pede registro de execução, mas a citação vem de política: a política diz que faz, não prova que fez
                item["evidence_mismatch"] = item["expected"] == "registro" and ch.document.evidence_class == "documento"
        if item["declaration"] and not item["quote_verified"]:  # resposta da entrevista continua valendo como declaração
            item["evidence_class"] = "declaracao"
            item["ai_status"] = item["declaration"]["status"]
        item["status"], item["evidence"] = item["ai_status"], item["evidence_class"]  # pré-preenchido para o validador
        criteria.append(item)

    sts = {c["ai_status"] for c in criteria}
    status = "atendida" if sts == {"atende"} else "ausente" if sts == {"nao"} else "parcial"
    if tr is None:
        tr = TaskResult(assessment_id=assessment_id, task_id=tid)
        db.add(tr)
    tr.ai_status, tr.ai_summary, tr.ai_confidence, tr.ai_provider = status, res["summary"], res["confidence"], provider[:40]
    tr.discarded_quotes, tr.criteria, tr.status, tr.validated_at = discarded, criteria, "pending", None
    db.commit()
    return tr


def _ask_batch(llm, items: list[tuple[dict, list]]) -> tuple[dict[str, dict], str, Exception | None]:
    """Roda numa thread: só conversa com a IA (nada de banco aqui)."""
    if llm.exhausted:
        return {}, llm.name, QuotaExceeded("cota esgotada")
    try:
        out = llm.evaluate_batch(items)
        return out, llm.name, None
    except Exception as e:
        log.warning("IA falhou no lote %s: %s", [t["id"] for t, _ in items], e)
        return {}, llm.name, e


def run_all(assessment_id: int, only: list[str] | None = None):
    tids = only or list(catalog.tasks())
    prog = PROGRESS[assessment_id] = {"running": True, "done": 0, "total": len(tids), "current": None, "error": None,
                                      "warning": None, "fallback": 0, "calls": 0}
    db = SessionLocal()
    try:
        index, llm = build_index(db, assessment_id), get_llm()
        tasks = [catalog.task(t) for t in tids]
        items = [(t, _hits(index, t)) for t in tasks]
        size = config.LLM_BATCH_SIZE if llm.batch_native else 1
        batches = [items[i:i + size] for i in range(0, len(items), size)]
        workers = 1 if isinstance(llm, MockLLM) else config.LLM_CONCURRENCY
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(_ask_batch, llm, b): b for b in batches}
            for fut in as_completed(futures):
                batch = futures[fut]
                answers, provider, err = fut.result()
                prog["calls"] += 1
                for task, hits in batch:  # grava no banco nesta thread (a sessão não é thread-safe)
                    prog["current"] = task["id"]
                    raw = answers.get(task["id"])
                    p = provider
                    if raw is None:  # IA falhou ou esqueceu esta tarefa: modo sem IA só nela
                        raw = MockLLM().evaluate(task, hits)
                        p = "mock" if isinstance(llm, MockLLM) else _fallback_name(llm, err or ValueError("sem resposta"))
                        if not isinstance(llm, MockLLM):
                            prog["fallback"] += 1
                    _apply(db, assessment_id, task, hits, index, raw, p)
                    prog["done"] += 1
        if prog["fallback"]:
            why = "a cota diária da IA acabou" if llm.exhausted else "a IA falhou"
            prog["warning"] = (f"{prog['fallback']} de {len(tids)} tarefas foram avaliadas pelo modo sem IA porque {why}. "
                               "Reanalise essas tarefas mais tarde.")
    except Exception as e:
        PROGRESS[assessment_id]["error"] = str(e)
        log.error(traceback.format_exc())
    finally:
        PROGRESS[assessment_id]["running"] = False
        PROGRESS[assessment_id]["current"] = None
        db.close()


def start(assessment_id: int) -> bool:
    if PROGRESS.get(assessment_id, {}).get("running"):
        return False
    PROGRESS[assessment_id] = {"running": True, "done": 0, "total": len(catalog.tasks()), "current": None, "error": None,
                               "warning": None, "fallback": 0, "calls": 0}
    threading.Thread(target=run_all, args=(assessment_id,), daemon=True).start()
    return True
