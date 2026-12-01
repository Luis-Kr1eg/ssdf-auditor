"""Laudo em Excel no formato da planilha de auditoria do grupo (templates/planilha_auditoria.xlsx).

A planilha-modelo é copiada e preenchida; a formatação dela não é alterada:
- Checklist: Controles atuais, Constatações, Evidência objetiva, X em Atende / Parcial / Não atende / N.A., Plano de ação;
- abas de gráficos: dados e gráficos de verdade no lugar das instruções em vermelho;
- aba nova "Detalhe por critério", no estilo do gabarito (126 critérios, com o porquê e o arquivo de evidência).

O resultado vem SÓ do cálculo do código (scoring.py). Tarefa validada usa a decisão do profissional;
pendente usa a sugestão da IA e fica marcada como "pendente de validação".
"""
import io
import re
from copy import copy
from datetime import date
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import catalog
from ..analysis.evidence_type import LABELS
from ..models import Assessment, InterviewTurn, TaskResult
from ..scoring import scoring

TEMPLATE = Path(__file__).parent / "templates" / "planilha_auditoria.xlsx"
TASK_RE = re.compile(r"\s*((?:PO|PS|PW|RV)\.\d+\.\d+)")
COL = {"controles": 5, "constatacoes": 9, "evidencia": 10, "atende": 11, "parcial": 12, "nao": 13, "na": 14, "plano": 15}
RESULT_COLS = ("atende", "parcial", "nao", "na")
ST_TXT = {"atende": "Atende", "parcial": "Atende parcialmente", "nao": "Não atende"}
EVIDENCE_TXT = {"documento": "o documento (política, procedimento ou padrão aprovado, com versão e data)",
                "artefato": "o artefato técnico (ex.: SBOM, YAML do pipeline, configuração exportada)",
                "registro": "um registro de execução com data e resultado (ex.: relatório, log, ata, pull request)"}

ARIAL = "Arial"
THIN = Side(style="thin", color="FFBFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor="FFDDE7F2")
RESULT_FILL = {"Conforme": "FFD9F2DC", "Parcial": "FFFFF2CC", "Não conforme": "FFF8D7DA", "Não se aplica": "FFEDEDED"}


# ---------------------------------------------------------------- dados
def _facts(db: Session, aid: int) -> dict:
    a = db.get(Assessment, aid)
    results = db.scalars(select(TaskResult).where(TaskResult.assessment_id == aid)).all()
    turns = db.scalars(select(InterviewTurn).where(InterviewTurn.assessment_id == aid).order_by(InterviewTurn.id)).all()
    score = scoring.compute(results, a.org_name)
    return {"a": a, "by": {r.task_id: r for r in results}, "score": score,
            "rows": {t["id"]: t for t in score["tasks"]}, "turns": turns}


def _keys(tr: TaskResult) -> tuple[str, str]:
    return ("status", "evidence") if tr.status == "validated" else ("ai_status", "evidence_class")


def task_result(tr: TaskResult | None) -> str:
    """Coluna marcada no Checklist: atende | parcial | nao | na (pela nota da tarefa, já com o teto por tipo de evidência)."""
    if tr is None:
        return "nao"
    s = scoring.task_score(tr, use_ai=tr.status != "validated")
    if s is None:
        return "na"
    return "atende" if s >= 100 else "nao" if s <= 0 else "parcial"


def criterion_result(tr: TaskResult | None, c: dict) -> str:
    if tr is not None and tr.na:
        return "Não se aplica"
    if tr is None:
        return "Não conforme"
    ks, ke = _keys(tr)
    v = scoring.criterion_value(c.get(ks, "nao"), c.get(ke, "nenhuma"))
    return "Conforme" if v >= 1 else "Parcial" if v > 0 else "Não conforme"


def _skipped(turns: list, task_id: str) -> set[str]:
    return {cid for t in turns if t.task_id == task_id and t.skipped for cid in t.criterion_ids}


def _why(tr: TaskResult | None, c: dict, skipped: set[str]) -> str:
    if tr is not None and tr.na:
        return f"Tarefa marcada como não aplicável. {tr.note}".strip()
    if c.get("quote_verified"):
        loc = f"{c.get('doc_name')}" + (f", p. {c['page']}" if c.get("page") else "")
        txt = f'Comprovado: "{c.get("quote", "")[:600]}" ({loc}).'
        if c.get("evidence_mismatch"):
            txt += " Atenção: o critério pede registro de execução e a citação vem de política."
        elif c.get("evidence_class") == "registro_incompleto":
            txt += " Registro sem data ou sem resultado (teto de 50%)."
        d = c.get("declaration") or {}
        if d.get("status") and d["status"] != c.get("ai_status"):
            txt += f' Divergência: na entrevista foi declarado "{ST_TXT.get(d["status"], d["status"])}" ("{d.get("answer", "")[:200]}").'
        return txt
    d = c.get("declaration")
    if d:
        return f'Declaração na entrevista ({d.get("respondent") or "entrevistado"}): "{d.get("answer", "")[:600]}". Vale até 50% sem documento.'
    if c["id"] in skipped:
        return "Pergunta pulada na entrevista: sem evidência."
    if c.get("discarded_quote"):
        return "A IA citou um trecho que não existe no documento; a citação foi descartada."
    return "Nenhum trecho dos documentos analisados comprova o critério." if tr is not None else "Tarefa não avaliada (sem documentos nem entrevista)."


# ---------------------------------------------------------------- utilidades de planilha
def _anchor(ws, row: int, col: int):
    """Célula que guarda o valor (canto superior esquerdo, se estiver mesclada)."""
    for m in ws.merged_cells.ranges:
        if m.min_row <= row <= m.max_row and m.min_col <= col <= m.max_col:
            return ws.cell(m.min_row, m.min_col)
    return ws.cell(row, col)


def _put(ws, row: int, col: int, value):
    _anchor(ws, row, col).value = value


def _task_blocks(ws) -> dict[str, tuple[int, int]]:
    """{task_id: (primeira_linha, última_linha)} no Checklist."""
    out = {}
    for r in range(7, ws.max_row + 1):
        v = ws.cell(r, 1).value
        m = TASK_RE.match(v) if isinstance(v, str) else None
        if not m:
            continue
        end = r
        for mr in ws.merged_cells.ranges:
            if mr.min_col == 1 and mr.min_row == r:
                end = mr.max_row
        out[m.group(1)] = (r, end)
    return out


def _fix_merges(ws, blocks: dict[str, tuple[int, int]]):
    """Na planilha-modelo há células mescladas que atravessam duas tarefas (ex.: K140:K142 pega RV.2.1 e RV.2.2).
    Nas colunas que o laudo preenche (E a O), divide essas mesclagens para cada tarefa ter a sua célula."""
    spans = sorted(blocks.values())
    for m in list(ws.merged_cells.ranges):
        if m.max_col < COL["controles"] or m.min_col > COL["plano"]:
            continue
        inside = [(max(m.min_row, a), min(m.max_row, b)) for a, b in spans if a <= m.max_row and b >= m.min_row]
        if len(inside) <= 1:
            continue
        cols = (m.min_col, m.max_col)
        ws.unmerge_cells(str(m))
        for a, b in inside:
            if b > a or cols[1] > cols[0]:
                ws.merge_cells(start_row=a, end_row=b, start_column=cols[0], end_column=cols[1])


def _font(cell, bold=False, size=11, color=None):
    cell.font = Font(name=ARIAL, bold=bold, size=size, color=color)


def _header(ws, row: int, col: int, values: list[str]):
    for i, v in enumerate(values):
        c = ws.cell(row, col + i, v)
        _font(c, bold=True)
        c.fill, c.border = HEAD_FILL, BOX
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _cells(ws, row: int, col: int, values: list, fmt: str | None = None):
    for i, v in enumerate(values):
        c = ws.cell(row, col + i, v)
        _font(c)
        c.border = BOX
        c.alignment = Alignment(vertical="center", wrap_text=True)
        if fmt and i > 0:
            c.number_format = fmt


def _clear(ws, cells: list[str]):
    for ref in cells:
        c = _anchor(ws, ws[ref].row, ws[ref].column)
        c.value = None


def _chart_style(ch, title: str, y_title: str | None = None, x_title: str | None = None):
    ch.title = title
    ch.roundedCorners = False
    if ch.legend is not None:
        ch.legend.overlay = False
    if hasattr(ch, "x_axis") and not isinstance(ch, PieChart):
        ch.x_axis.delete = False
        ch.y_axis.delete = False
        if y_title:
            ch.y_axis.title = y_title
        if x_title:
            ch.x_axis.title = x_title
    return ch


# ---------------------------------------------------------------- abas
def _fill_checklist(ws, f: dict, equipe: str | None, data_txt: str):
    a = f["a"]
    _put(ws, 3, 1, f"Data: {data_txt}")
    _put(ws, 4, 1, f"Equipe Auditora: {equipe or '(não informada)'}")
    _put(ws, 5, 1, f"Organização auditada: {a.org_name}" + (f" · Escopo: {a.scope}" if a.scope else ""))
    _font(_anchor(ws, 5, 1), bold=True, size=12)

    blocks = _task_blocks(ws)
    _fix_merges(ws, blocks)
    last = max(e for _, e in blocks.values())
    missing = [tid for tid in catalog.tasks() if tid not in blocks]
    if missing:  # tarefas do catálogo que a planilha-modelo não tem (ex.: PO.2.1): entram no fim, com o mesmo estilo
        src = blocks.get("PO.1.1", (8, 8))[0]
        r = last + 2
        _put(ws, r, 1, "Tarefas do NIST SP 800-218 v1.1 que não estavam na planilha-modelo")
        _font(ws.cell(r, 1), bold=True, size=12)
        for tid in missing:
            r += 1
            t = catalog.task(tid)
            for col in range(1, 16):
                s, d = ws.cell(src, col), ws.cell(r, col)
                d.font, d.border, d.alignment, d.fill = copy(s.font), copy(s.border), copy(s.alignment), copy(s.fill)
            ws.row_dimensions[r].height = ws.row_dimensions[src].height
            ws.cell(r, 1, f"{tid}: {t['text']}")
            ws.cell(r, 2, "NIST 800-218 v1.1")
            ws.cell(r, 3, "; ".join(f"{chr(97 + i)}) {e}" for i, e in enumerate(t.get("examples", [])[:4])))
            ws.cell(r, 4, " ".join(f"{i + 1}) {c['text']}" for i, c in enumerate(t["criteria"])))
            ws.cell(r, 6, "\n".join(f"{i + 1}) {'R' if c['evidence'] == 'registro' else 'D'}" for i, c in enumerate(t["criteria"])))
            ws.cell(r, 8, "Revisão de documentos\nEntrevista")
            blocks[tid] = (r, r)

    for tid, (r0, r1) in blocks.items():
        if tid not in catalog.tasks():
            continue
        task, tr = catalog.task(tid), f["by"].get(tid)
        for r in range(r0, r1 + 1):  # limpa o que veio preenchido na planilha-modelo
            for key in ("controles", "constatacoes", "evidencia", *RESULT_COLS, "plano"):
                cell = ws.cell(r, COL[key])
                if type(cell).__name__ != "MergedCell":
                    cell.value = None
        res = task_result(tr)
        mark = _anchor(ws, r0, COL[res])
        mark.value = "X"
        mark.alignment = Alignment(horizontal="center", vertical="center")

        crit = {c["id"]: c for c in (tr.criteria if tr else [])}
        skipped = _skipped(f["turns"], tid)
        ks, ke = _keys(tr) if tr else ("ai_status", "evidence_class")

        # Controles atuais: o que a empresa declarou na entrevista e a nota do validador
        decl = []
        for c in task["criteria"]:
            d = crit.get(c["id"], {}).get("declaration")
            if d and d.get("answer") and d["answer"] not in decl:
                decl.append(d["answer"])
        ctrl = "\n".join(f"• {x}" for x in decl)
        if tr is not None and tr.note:
            ctrl += ("\n" if ctrl else "") + f"Observação do validador: {tr.note}"
        _put(ws, r0, COL["controles"], ctrl or None)

        # Constatações: conclusão por critério
        lines = []
        if tr is None:
            lines.append("Tarefa não avaliada (sem documentos analisados nem resposta na entrevista).")
        elif tr.na:
            lines.append("Não se aplica ao escopo avaliado." + (f" {tr.note}" if tr.note else ""))
        else:
            if tr.status != "validated":
                lines.append("[Pendente de validação: sugestão da IA conferida pelo código]")
            if tr.ai_summary:
                lines.append(tr.ai_summary)
            for i, c in enumerate(task["criteria"], 1):
                r = crit.get(c["id"], {})
                st = ST_TXT.get(r.get(ks, "nao"), "Não atende")
                ev = LABELS.get(r.get(ke, "nenhuma"), r.get(ke, "nenhuma"))
                extra = " — pulado na entrevista" if c["id"] in skipped and not r.get("quote_verified") else ""
                d = r.get("declaration") or {}
                if r.get("quote_verified") and d.get("status") and d["status"] != r.get("ai_status"):
                    extra += f" — divergência: o entrevistado declarou \"{ST_TXT.get(d['status'], d['status'])}\", mas o documento comprova"
                lines.append(f"{i}) {st} ({ev}): {c['text']}{extra}")
        _put(ws, r0, COL["constatacoes"], "\n".join(lines))

        # Evidência objetiva analisada: citações conferidas e declarações
        evid = []
        for c in task["criteria"]:
            r = crit.get(c["id"], {})
            if r.get("quote_verified"):
                evid.append(f"{r.get('doc_name')}" + (f" (p. {r['page']})" if r.get("page") else "") + f': "{r.get("quote", "")[:300]}"')
            elif r.get("declaration"):
                d = r["declaration"]
                evid.append(f"Declaração de {d.get('respondent') or 'entrevistado'} (entrevista)")
        evid = list(dict.fromkeys(evid))
        _put(ws, r0, COL["evidencia"], "\n".join(evid) or "Nenhuma evidência objetiva.")

        # Plano de ação: o que falta comprovar
        acts = []
        if tr is None or not tr.na:
            for c in task["criteria"]:
                r = crit.get(c["id"], {})
                v = scoring.criterion_value(r.get(ks, "nao"), r.get(ke, "nenhuma")) if tr else 0
                if v >= 1:
                    continue
                need = EVIDENCE_TXT.get(c["evidence"], "um documento que comprove")
                if r.get(ke) == "declaracao":
                    acts.append(f"Formalizar e anexar {need} que comprove: {c['text']}")
                else:
                    acts.append(f"Implantar/comprovar: {c['text']} Evidência esperada: {need}.")
        if tr is not None and tr.status != "validated" and not tr.na:
            acts.append("Profissional deve validar esta tarefa no sistema.")
        _put(ws, r0, COL["plano"], "\n".join(f"{i}) {x}" for i, x in enumerate(acts, 1)) or "Manter os controles e as evidências atualizados.")

        for key in ("controles", "constatacoes", "evidencia", "plano"):
            cell = _anchor(ws, r0, COL[key])
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if cell.font is None or cell.font.name != ARIAL:
                cell.font = Font(name=ARIAL, size=11)
    return blocks


def _conformidade(ws, last_row: int):
    _clear(ws, ["F15"])
    rng = f"Checklist!${{c}}$7:${{c}}${last_row}"
    ws["E10"], ws["E11"] = "Quantidade", "%"
    for ref in ("E10", "E11"):
        _font(ws[ref], bold=True)
    for i, col in enumerate("KLMN"):
        cnt = ws.cell(10, 6 + i)
        cnt.value = f'=COUNTIF({rng.format(c=col)},"X")'
        pct = ws.cell(11, 6 + i)
        pct.value = f"=IF(SUM($F$10:$I$10)=0,0,{get_column_letter(6 + i)}10/SUM($F$10:$I$10))"
        pct.number_format = "0.0%"
        for c in (cnt, pct):
            c.border, c.alignment = BOX, Alignment(horizontal="center")
            _font(c)
    ws["E12"] = "Tarefas avaliadas"
    ws["F12"] = "=SUM(F10:I10)"
    for ref in ("E12", "F12"):
        _font(ws[ref], bold=True)
    pie = PieChart()
    pie.add_data(Reference(ws, min_col=6, max_col=9, min_row=10), from_rows=True, titles_from_data=False)
    pie.set_categories(Reference(ws, min_col=6, max_col=9, min_row=9))
    pie.dataLabels = DataLabelList()
    pie.dataLabels.showPercent = True
    _chart_style(pie, "Conformidade das tarefas SSDF")
    pie.height, pie.width = 9, 14
    ws.add_chart(pie, "B14")
    bar = BarChart()
    bar.add_data(Reference(ws, min_col=6, max_col=9, min_row=10), from_rows=True, titles_from_data=False)
    bar.set_categories(Reference(ws, min_col=6, max_col=9, min_row=9))
    bar.legend = None
    bar.dataLabels = DataLabelList()
    bar.dataLabels.showVal = True
    _chart_style(bar, "Tarefas por resultado", y_title="Tarefas")
    bar.height, bar.width = 9, 14
    ws.add_chart(bar, "J14")


def _evidencia(ws, f: dict):
    _clear(ws, ["B8"])
    ws["B2"] = "Evidência esperada x analisada"
    _font(ws["B2"], bold=True, size=14)
    ws["B3"] = "Critérios de cada grupo (evidências esperadas) e quantos foram comprovados por documento, artefato ou registro, só por declaração verbal, ou ficaram sem evidência."
    _font(ws["B3"])
    ws.column_dimensions["B"].width = 26
    for col in "CDEFG":
        ws.column_dimensions[col].width = 18
    _header(ws, 5, 2, ["Grupo", "Esperadas (critérios)", "Comprovadas (documento/artefato/registro)", "Só declaração", "Sem evidência", "% comprovado"])
    r = 6
    for g in catalog.load()["groups"]:
        exp = ok = decl = 0
        for p in g["practices"]:
            for t in p["tasks"]:
                tr = f["by"].get(t["id"])
                if tr is not None and tr.na:
                    continue
                crit = {c["id"]: c for c in (tr.criteria if tr else [])}
                for c in catalog.task(t["id"])["criteria"]:
                    exp += 1
                    x = crit.get(c["id"], {})
                    if x.get("quote_verified"):
                        ok += 1
                    elif x.get("declaration"):
                        decl += 1
        _cells(ws, r, 2, [f"{g['id']} — {g['name_pt']}", exp, ok, decl, f"=C{r}-D{r}-E{r}", f"=IF(C{r}=0,0,D{r}/C{r})"])
        ws.cell(r, 7).number_format = "0.0%"
        r += 1
    _cells(ws, r, 2, ["Total", f"=SUM(C6:C{r - 1})", f"=SUM(D6:D{r - 1})", f"=SUM(E6:E{r - 1})", f"=SUM(F6:F{r - 1})", f"=IF(C{r}=0,0,D{r}/C{r})"])
    ws.cell(r, 7).number_format = "0.0%"
    for c in range(2, 8):
        _font(ws.cell(r, c), bold=True)
    ws.cell(r + 1, 2, "Fonte: evidências anexadas e respostas da entrevista registradas no sistema; citação só conta depois de conferida no documento.")
    _font(ws.cell(r + 1, 2), size=9, color="FF666666")
    ch = BarChart()
    ch.type = "col"
    ch.add_data(Reference(ws, min_col=3, max_col=6, min_row=5, max_row=r - 1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=2, min_row=6, max_row=r - 1))
    _chart_style(ch, "Evidência esperada x analisada por grupo", y_title="Critérios")
    ch.height, ch.width = 10, 22
    ws.add_chart(ch, f"B{r + 3}")


TEST_TYPES = ["Revisão de documentos", "Entrevista", "Inspeção", "Observação", "Indagação", "Reexecução", "Recálculo", "Confirmação externa", "Testes"]


def _tipos_teste(ws, last_row: int):
    _clear(ws, ["E10"])
    ws["B2"] = "Tipos de teste previstos no Checklist"
    _font(ws["B2"], bold=True, size=14)
    ws.column_dimensions["B"].width = 28
    ws.column_dimensions["C"].width = 18
    _header(ws, 4, 2, ["Tipo de teste", "Tarefas"])
    for i, t in enumerate(TEST_TYPES):
        _cells(ws, 5 + i, 2, [t, f'=COUNTIF(Checklist!$H$7:$H${last_row},"*{t}*")'])
    end = 5 + len(TEST_TYPES) - 1
    ws.cell(end + 1, 2, "Uma tarefa pode usar mais de um tipo de teste (coluna H do Checklist).")
    _font(ws.cell(end + 1, 2), size=9, color="FF666666")
    ch = BarChart()
    ch.type = "bar"
    ch.add_data(Reference(ws, min_col=3, min_row=4, max_row=end), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=2, min_row=5, max_row=end))
    ch.legend = None
    ch.dataLabels = DataLabelList()
    ch.dataLabels.showVal = True
    _chart_style(ch, "Tipos de teste utilizados", x_title=None, y_title="Tarefas")
    ch.height, ch.width = 10, 18
    ws.add_chart(ch, "E4")


def _outro(ws, f: dict):
    _clear(ws, ["B7", "B8", "B11"])
    ws["B11"].fill = PatternFill(fill_type=None)
    s = f["score"]
    ws["B2"] = "Nota de conformidade por prática SSDF"
    _font(ws["B2"], bold=True, size=14)
    ws["B3"] = (f"Nota geral validada: {s['overall']}% · Faixa: {s['band']} · {s['validated']} de {s['total']} tarefas validadas. "
                "Mostra onde concentrar o plano de ação antes da auditoria externa.")
    _font(ws["B3"])
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 52
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 16
    _header(ws, 5, 2, ["Prática", "Nome", "Nota validada", "Projeção (IA)"])
    proj = {}
    for t in s["tasks"]:
        proj.setdefault(t["practice"], []).append(t["projected"])
    r = 6
    for g in s["groups"]:
        for p in g["practices"]:
            vals = [x for x in proj.get(p["id"], []) if x is not None]
            pj = round(sum(vals) / len(vals), 1) if vals else 0.0
            _cells(ws, r, 2, [p["id"], p["name"], p["score"] / 100, pj / 100], fmt="0.0%")
            ws.cell(r, 3).number_format = "General"
            r += 1
    ws.cell(r, 2, "Nota = média das tarefas (critério conforme 1, parcial 0,5, não conforme 0, com teto de 50% para declaração). Projeção = sugestão da IA ainda não validada.")
    _font(ws.cell(r, 2), size=9, color="FF666666")
    ch = BarChart()
    ch.type = "col"
    ch.add_data(Reference(ws, min_col=4, max_col=5, min_row=5, max_row=r - 1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=2, min_row=6, max_row=r - 1))
    ch.y_axis.scaling.min, ch.y_axis.scaling.max = 0, 1
    ch.y_axis.number_format = "0%"
    _chart_style(ch, "Nota por prática SSDF", y_title="Nota")
    ch.height, ch.width = 10, 26
    ws.add_chart(ch, "G5")


def _detalhe(wb, f: dict):
    ws = wb.create_sheet("Detalhe por critério")
    heads = ["Grupo", "Tarefa", "Nome da tarefa", "Critério", "Texto do critério", "Evidência esperada", "Resultado", "Por quê", "Arquivo(s) de evidência", "Validação"]
    widths = [7, 9, 34, 12, 48, 11, 15, 80, 40, 16]
    _header(ws, 1, 1, heads)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    r = 2
    for tid in catalog.tasks():
        task, tr = catalog.task(tid), f["by"].get(tid)
        crit = {c["id"]: c for c in (tr.criteria if tr else [])}
        skipped = _skipped(f["turns"], tid)
        val = "validada" if tr is not None and tr.status == "validated" else "pendente" if tr is not None else "não avaliada"
        for c in task["criteria"]:
            x = {**c, **crit.get(c["id"], {})}
            res = criterion_result(tr, x)
            files = x.get("doc_name") or ""
            vals = [task["group"], tid, task["name_pt"], c["id"], c["text"], c["evidence"], res, _why(tr, x, skipped), files, val]
            for i, v in enumerate(vals, 1):
                cell = ws.cell(r, i, v)
                _font(cell, size=10)
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.border = BOX
            ws.cell(r, 7).fill = PatternFill("solid", fgColor=RESULT_FILL[res])
            r += 1
    ws.freeze_panes = "E2"
    ws.auto_filter.ref = f"A1:J{r - 1}"
    ws["A1"].comment = Comment("Resultado calculado pelo sistema: tarefa validada usa a decisão do profissional; pendente usa a sugestão da IA.", "auditor-ssdf")
    return ws


def _sheet(wb, prefix: str):
    """Aba da planilha-modelo pelo começo do nome (sem depender de acentos ou maiúsculas)."""
    norm = lambda s: re.sub(r"[^a-z]", "", s.lower().translate(str.maketrans("áâãàéêíóôõúç", "aaaaeeiooouc")))
    for ws in wb.worksheets:
        if norm(ws.title).startswith(norm(prefix)):
            return ws
    return wb.create_sheet(prefix)


def build_xlsx(db: Session, aid: int, equipe: str | None = None, data_txt: str | None = None) -> bytes:
    f = _facts(db, aid)
    wb = load_workbook(TEMPLATE)
    data_txt = data_txt or date.today().strftime("%d/%m/%Y")
    blocks = _fill_checklist(_sheet(wb, "Checklist"), f, equipe, data_txt)
    last = max(e for _, e in blocks.values())
    _conformidade(_sheet(wb, "Gráfico de conformidade"), last)
    _evidencia(_sheet(wb, "Evidência esperada"), f)
    _tipos_teste(_sheet(wb, "Tipos de teste"), last)
    _outro(_sheet(wb, "outro gráfico"), f)
    _detalhe(wb, f)
    wb.calculation.fullCalcOnLoad = True  # o Excel recalcula as fórmulas ao abrir
    wb.active = 0
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
