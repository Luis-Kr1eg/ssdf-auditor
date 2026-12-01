"""Hierarquia da evidência (decisão metodológica, ver docs/metodologia_maturidade.md).

  documento   política, procedimento, padrão                         peso cheio
  artefato    SBOM, SARIF, YAML de pipeline, configuração            peso cheio
  registro    registro de execução COM data E resultado              peso cheio
  registro_incompleto  registro sem data ou sem resultado            teto 50%
  declaracao  resposta verbal na entrevista, sem artefato            teto 50%
"""
import re

FULL = {"documento", "artefato", "registro"}
CAP = {"registro_incompleto": 0.5, "declaracao": 0.5, "nenhuma": 0.5}
LABELS = {"documento": "Documento", "artefato": "Artefato técnico", "registro": "Registro de execução",
          "registro_incompleto": "Registro sem data ou resultado", "declaracao": "Declaração verbal", "nenhuma": "Sem evidência"}

DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2} de (jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-zç]* de \d{4}|"
                  r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{1,2},? \d{4})", re.I)
RESULT = re.compile(r"\b(resultado|result|aprovad[oa]|approved|conclu[ií]d[oa]|sucesso|success|passed|failed|falh[aou]|"
                    r"\d+ (achados|findings|vulnerabilidades|issues|componentes|pacotes)|corrigid[oa]|fixed|merged|status)\b", re.I)


def classify(doc_class: str, chunk_text: str, doc_meta: dict | None = None) -> dict:
    meta = doc_meta or {}
    has_date = bool(DATE.search(chunk_text)) or bool(meta.get("date"))
    has_result = bool(RESULT.search(chunk_text))
    cls = doc_class
    if doc_class == "registro" and not (has_date and has_result):
        cls = "registro_incompleto"
    return {"evidence_class": cls, "has_date": has_date, "has_result": has_result}


def cap(evidence: str) -> float:
    return 1.0 if evidence in FULL else CAP.get(evidence, 0.5)
