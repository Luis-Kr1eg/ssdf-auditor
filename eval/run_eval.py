"""Avaliação do RAG sobre as amostras fictícias.

  recall@k            fração das tarefas com gold em que algum trecho recuperado contém um trecho-ouro
  validade de citação fração das citações da IA que existem literalmente no texto (antes do descarte)
  concordância        fração das tarefas em que o status sugerido pela IA = rótulo manual do gold_set

Uso (em app/backend):  python ../../eval/run_eval.py [--k 5]
Com IA real: LLM_PROVIDER=ollama LLM_MODEL=qwen2.5:7b python ../../eval/run_eval.py
"""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/eval.db")
os.environ.setdefault("UPLOAD_DIR", tempfile.mkdtemp())

from app import catalog  # noqa: E402
from app.analysis import citation_check, evaluator  # noqa: E402
from app.api.documents import ingest  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.llm.base import get_llm  # noqa: E402
from app.models import Assessment  # noqa: E402
from app.rag.retrieval import task_query  # noqa: E402
from app.textutil import norm  # noqa: E402


def main(k: int):
    Base.metadata.create_all(engine)
    db = SessionLocal()
    a = Assessment(org_name="eval")
    db.add(a)
    db.commit()
    for p in sorted((ROOT / "samples").glob("*")):
        if p.is_file() and p.name != "README.md":
            ingest(db, a, p.name, p.read_bytes())
    index, llm = evaluator.build_index(db, a.id), get_llm()
    gold = [json.loads(l) for l in (ROOT / "eval" / "gold_set.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    hit = n_gold = quotes = valid = agree = 0
    for g in gold:
        task = catalog.task(g["task"])
        hits = index.search(task_query(task), k=k, prefer=task["expected_evidence"])
        if g["gold"]:
            n_gold += 1
            ok = any(norm(s) in norm(h.text) for h in hits for s in g["gold"])
            hit += ok
            if not ok:
                print(f"  falta em {g['task']}: nenhum dos trechos-ouro no top-{k}")
        raw = llm.evaluate(task, hits)
        by = {h.chunk_id: h for h in hits}
        for c in raw.get("criteria", []):
            if c.get("quote"):
                quotes += 1
                valid += citation_check.verify(c["quote"], c.get("chunk_id"), by) is not None
        tr = evaluator.evaluate_task(db, a.id, g["task"], index, llm)
        agree += tr.ai_status == g["label"]
    print(f"Provedor: {llm.name}")
    print(f"recall@{k}: {hit}/{n_gold} = {hit / max(n_gold, 1):.2f}")
    print(f"validade das citações: {valid}/{quotes} = {valid / max(quotes, 1):.2f}")
    print(f"concordância com rótulo manual: {agree}/{len(gold)} = {agree / len(gold):.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=5)
    main(ap.parse_args().k)
