"""Faixas de maturidade. O SSDF NÃO define níveis: esta escala é decisão metodológica do projeto
(inspirada nos níveis 0-3 do OWASP SAMM e na lógica de prontidão do BSIMM). Ver docs/metodologia_maturidade.md."""

TARGET = 80          # nota geral mínima para "Pronta para auditoria externa"
MIN_GROUP = 60       # nenhum grupo (PO, PS, PW, RV) abaixo disso para estar pronta

BANDS = [
    (20, "Inicial", "Práticas ad hoc ou não evidenciadas. Longe de uma auditoria externa."),
    (40, "Em estruturação", "Há iniciativas isoladas, mas faltam processos definidos e registros."),
    (60, "Definida", "Processos definidos em boa parte das práticas; faltam execução comprovada e registros."),
    (TARGET, "Parcialmente pronta", "A maioria das práticas está evidenciada; restam lacunas relevantes."),
    (101, "Pronta para auditoria externa", "Práticas evidenciadas e validadas em todos os grupos."),
]


def band(score: float) -> tuple[str, str]:
    for limit, name, desc in BANDS:
        if score < limit:
            return name, desc
    return BANDS[-1][1], BANDS[-1][2]


def readiness(overall: float, groups: list[dict], validated: int, applicable: int) -> tuple[str, str, bool, list[str]]:
    name, desc = band(overall)
    reasons = []
    if any(g["score"] < MIN_GROUP for g in groups):
        reasons.append(f"há grupo abaixo de {MIN_GROUP}%: " + ", ".join(g["id"] for g in groups if g["score"] < MIN_GROUP))
    if validated < applicable:
        reasons.append(f"{applicable - validated} tarefas ainda sem validação do profissional")
    ready = overall >= TARGET and not reasons
    if name == BANDS[-1][1] and not ready:
        name, desc = BANDS[-2][1], "Nota alta, mas " + "; ".join(reasons) + "."
    return name, desc, ready, reasons
