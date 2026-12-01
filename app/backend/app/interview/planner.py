"""Escolhe o que perguntar na entrevista, na ordem do framework (PO -> PS -> PW -> RV).

Entram todas as tarefas do catálogo, mesmo sem análise de documentos (modo entrevista do zero).
Ficam de fora: tarefas "não se aplica", tarefas já atendidas, critérios já comprovados por citação conferida
e critérios já perguntados (respondidos ou pulados).
"""
from .. import catalog


def gaps(results: list, asked_criteria: set[str]) -> list[tuple[dict, list[dict]]]:
    by = {r.task_id: r for r in results}
    out = []
    for tid in catalog.tasks():  # ordem do framework
        tr = by.get(tid)
        if tr is not None and (tr.na or tr.ai_status == "atendida"):
            continue
        task = catalog.task(tid)
        crit = tr.criteria if tr else []
        open_c = [c for c in task["criteria"]
                  if c["id"] not in asked_criteria
                  and not any(x["id"] == c["id"] and x.get("quote_verified") and x.get("ai_status") == "atende" for x in crit)]
        if open_c:
            out.append((task, open_c))
    return out
