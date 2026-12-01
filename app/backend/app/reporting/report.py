"""Dados do painel e do relatório. Pontos fortes e lacunas saem dos números; a IA só redige o texto."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import catalog
from ..llm.base import get_llm
from ..llm.mock import MockLLM
from ..models import Assessment, TaskResult
from ..scoring import scoring

DISCLAIMER = ("Este relatório é um diagnóstico preparatório baseado em autoavaliação assistida por IA e validada por um "
              "profissional. Ele não substitui uma auditoria ou atestação independente, não equivale a conformidade "
              "declarada perante o NIST ou clientes governamentais e não garante aprovação em auditoria externa. "
              "O NIST SP 800-218 não define níveis de maturidade: a escala usada aqui é metodologia deste projeto. "
              "Declarações verbais têm teto de 50% e devem ser substituídas por evidência documental antes da auditoria.")


def build(db: Session, aid: int, narrative: bool = True) -> dict:
    a = db.get(Assessment, aid)
    results = db.scalars(select(TaskResult).where(TaskResult.assessment_id == aid)).all()
    score = scoring.compute(results, a.org_name)
    by = {r.task_id: r for r in results}

    strengths = [{"id": t["id"], "name": t["name"], "group": t["group"], "score": t["score"], "evidence": t["evidence"]}
                 for t in score["tasks"] if t["score"] is not None and t["score"] >= 80]
    gaps = []
    for t in score["tasks"]:
        validated = t["status"] == "validated"
        basis = t["score"] if validated else t["projected"]  # pendente: prioriza pela sugestão da IA, sinalizando
        if basis is None or (validated and basis >= 80):
            continue
        task, tr = catalog.task(t["id"]), by.get(t["id"])
        crit = {c["id"]: c for c in (tr.criteria if tr else [])}
        ks, ke = ("status", "evidence") if validated else ("ai_status", "evidence_class")
        missing, declared = [], []
        for c in task["criteria"]:
            r = crit.get(c["id"], {})
            if r.get(ke) == "declaracao":
                declared.append(c["text"])
            if scoring.criterion_value(r.get(ks, "nao"), r.get(ke, "nenhuma")) < 1:
                missing.append(c["text"])
        if not missing and not validated:
            missing = ["Validar a tarefa (a IA sugere que está atendida)."]
        priority = "alta" if basis < 40 or (t["group"] in ("PS", "RV") and basis < 60) else "média" if basis < 60 else "baixa"
        gaps.append({"id": t["id"], "name": t["name"], "group": t["group"], "score": t["score"], "basis": basis,
                     "status": t["status"], "priority": priority, "missing": missing, "declared_only": declared,
                     "expected_evidence": task["expected_evidence"], "examples": task.get("examples", [])[:3]})
    order = {"alta": 0, "média": 1, "baixa": 2}
    gaps.sort(key=lambda g: (order[g["priority"]], g["basis"], g["id"]))

    out = {"assessment": {"id": a.id, "org_name": a.org_name, "scope": a.scope, "created_at": a.created_at.isoformat()},
           "catalog": catalog.load()["meta"], "score": score, "strengths": strengths, "gaps": gaps, "disclaimer": DISCLAIMER}
    if narrative:
        facts = {"org": a.org_name, "overall": score["overall"], "band": score["band"], "validated": score["validated"],
                 "total": score["total"], "groups": [{"id": g["id"], "score": g["score"]} for g in score["groups"]],
                 "strengths": strengths[:8], "gaps": [{k: g[k] for k in ("id", "name", "score", "priority", "missing")} for g in gaps[:10]]}
        llm = get_llm()
        try:
            n = llm.narrative(facts)
            n["provider"] = llm.name
        except Exception:
            n = {**MockLLM().narrative(facts), "provider": "mock"}
        out["narrative"] = n
    return out
