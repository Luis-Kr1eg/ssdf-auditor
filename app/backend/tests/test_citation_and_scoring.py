from types import SimpleNamespace as NS

from app.analysis import citation_check, evidence_type
from app.scoring import maturity, scoring


def test_citacao_literal_com_normalizacao():
    texto = "A branch  main é protegida:\nexige revisão obrigatória."
    assert citation_check.contains("a branch main e protegida", texto)
    assert citation_check.contains("A branch main ... revisão obrigatória", texto)
    assert not citation_check.contains("A branch main exige dois revisores", texto)
    assert not citation_check.contains("main", texto)  # curta demais


def test_verify_procura_em_outro_trecho():
    chunks = {1: NS(text="nada aqui"), 2: NS(text="O pipeline executa Semgrep em todo pull request.")}
    assert citation_check.verify("executa Semgrep em todo pull request", 1, chunks) == 2
    assert citation_check.verify("executa CodeQL", 1, chunks) is None


def test_registro_exige_data_e_resultado():
    assert evidence_type.classify("registro", "PR #1 aprovado em 2026-11-19")["evidence_class"] == "registro"
    assert evidence_type.classify("registro", "PR #1 revisado pelo time")["evidence_class"] == "registro_incompleto"


def test_pesos_de_evidencia():
    assert scoring.criterion_value("atende", "documento") == 1.0
    assert scoring.criterion_value("atende", "registro") == 1.0
    assert scoring.criterion_value("atende", "registro_incompleto") == 0.5
    assert scoring.criterion_value("atende", "declaracao") == 0.5   # teto de 50%
    assert scoring.criterion_value("parcial", "declaracao") == 0.5
    assert scoring.criterion_value("parcial", "artefato") == 0.5
    assert scoring.criterion_value("nao", "documento") == 0.0


def _tr(status, crit, na=False):
    return NS(task_id="PO.1.1", status=status, na=na, ai_status="parcial",
              criteria=[{"status": s, "evidence": e, "ai_status": s, "evidence_class": e} for s, e in crit])


def test_so_conta_depois_de_validar():
    crit = [("atende", "documento")] * 3
    assert scoring.task_score(_tr("pending", crit)) == 0.0
    assert scoring.task_score(_tr("pending", crit), use_ai=True) == 100.0
    assert scoring.task_score(_tr("validated", crit)) == 100.0
    assert scoring.task_score(_tr("validated", crit, na=True)) is None


def test_faixas_e_prontidao():
    assert maturity.band(10)[0] == "Inicial"
    assert maturity.band(85)[0] == "Pronta para auditoria externa"
    g = [{"id": "PO", "score": 90}, {"id": "RV", "score": 50}]
    name, _, ready, reasons = maturity.readiness(85, g, 42, 42)
    assert not ready and name == "Parcialmente pronta" and "RV" in reasons[0]
