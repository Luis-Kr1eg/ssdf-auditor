"""Nota calculada SÓ por código. A IA nunca altera estes números.

Critério:  valor = min(STATUS[status], TETO[tipo de evidência])
           STATUS: atende 1.0 | parcial 0.5 | nao 0
           TETO:   documento, artefato, registro (com data e resultado) 1.0 | registro incompleto, declaração 0.5
Tarefa:    média dos critérios x 100. Só conta se VALIDADA pelo profissional (pendente = 0). "Não se aplica" sai do cálculo.
Prática, grupo e geral: média simples das tarefas aplicáveis (todas as tarefas com o mesmo peso).
`projected` repete o cálculo aceitando as sugestões da IA sem validação (só para orientar; não é a nota).
"""
from statistics import mean

from .. import catalog
from ..analysis.evidence_type import LABELS, cap
from . import maturity

STATUS = {"atende": 1.0, "parcial": 0.5, "nao": 0.0}


def criterion_value(status: str, evidence: str) -> float:
    v = STATUS.get(status, 0.0)
    if v == 0:
        return 0.0
    return min(v, cap(evidence or "nenhuma"))


def task_score(tr, use_ai: bool = False) -> float | None:
    """0-100, ou None se 'não se aplica'."""
    if tr is None:
        return 0.0
    if tr.na and (tr.status == "validated" or use_ai):
        return None
    if tr.status != "validated" and not use_ai:
        return 0.0
    crit = tr.criteria or []
    if not crit:
        return 0.0
    key_s, key_e = ("ai_status", "evidence_class") if use_ai and tr.status != "validated" else ("status", "evidence")
    return round(100 * mean(criterion_value(c.get(key_s, "nao"), c.get(key_e, "nenhuma")) for c in crit), 1)


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return round(mean(xs), 1) if xs else 0.0


def compute(results: list, org: str = "") -> dict:
    by = {r.task_id: r for r in results}
    cat = catalog.load()
    rows, groups = [], []
    for g in cat["groups"]:
        g_scores, g_proj, practices = [], [], []
        for p in g["practices"]:
            p_scores = []
            for t in p["tasks"]:
                tr = by.get(t["id"])
                s, pj = task_score(tr), task_score(tr, use_ai=True)
                crit = tr.criteria if tr else []
                ev = {}
                for c in crit:
                    if c.get("status", "nao") != "nao":
                        ev[c.get("evidence", "nenhuma")] = ev.get(c.get("evidence", "nenhuma"), 0) + 1
                rows.append({"id": t["id"], "name": t["name_pt"], "group": g["id"], "practice": p["id"], "score": s,
                             "projected": pj, "ai_status": tr.ai_status if tr else None,
                             "status": tr.status if tr else "not_analyzed", "na": bool(tr and tr.na),
                             "evidence": {LABELS.get(k, k): v for k, v in ev.items()},
                             "declared_only": bool(ev) and set(ev) <= {"declaracao", "nenhuma"}})
                p_scores.append(s)
                g_scores.append(s)
                g_proj.append(pj)
            practices.append({"id": p["id"], "name": p["name_pt"], "score": _avg(p_scores)})
        groups.append({"id": g["id"], "name": g["name_pt"], "score": _avg(g_scores), "projected": _avg(g_proj), "practices": practices})
    applicable = [r for r in rows if r["score"] is not None]
    overall = _avg([r["score"] for r in applicable])
    validated = sum(1 for r in rows if r["status"] == "validated")
    band, desc, ready, reasons = maturity.readiness(overall, groups, validated, len(applicable))
    dist = {k: sum(1 for r in rows if r["ai_status"] == k) for k in ("atendida", "parcial", "ausente")}
    dist["nao_analisada"] = sum(1 for r in rows if r["ai_status"] is None)
    return {"org": org, "overall": overall, "projected": _avg([r["projected"] for r in rows]), "band": band,
            "band_description": desc, "ready": ready, "not_ready_reasons": reasons, "target": maturity.TARGET,
            "groups": groups, "tasks": rows, "validated": validated, "total": len(rows),
            "applicable": len(applicable), "ai_distribution": dist,
            "declared_only": sum(1 for r in rows if r["declared_only"])}
