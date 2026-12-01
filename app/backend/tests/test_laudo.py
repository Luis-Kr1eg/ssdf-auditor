"""Laudo .xlsx no formato da planilha de auditoria."""
import io
import time

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app import catalog
from app.main import app
from app.reporting.laudo import TASK_RE

c = TestClient(app)


def _assessment():
    a = c.post("/api/assessments", json={"org_name": "ACME Laudo"}).json()
    c.post(f"/api/assessments/{a['id']}/samples")
    c.post(f"/api/assessments/{a['id']}/analysis")
    for _ in range(200):
        if not c.get(f"/api/assessments/{a['id']}/analysis").json()["running"]:
            break
        time.sleep(0.05)
    return a["id"]


def test_laudo_preenche_checklist_graficos_e_detalhe():
    aid = _assessment()
    r = c.get(f"/api/assessments/{aid}/report.xlsx", params={"equipe": "Equipe Teste", "data": "01/12/2026"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxmlformats")
    wb = load_workbook(io.BytesIO(r.content))
    names = [ws.title for ws in wb.worksheets]
    assert names[0] == "Checklist" and "Detalhe por critério" in names and len(names) == 6

    ws = wb["Checklist"]
    assert ws["A3"].value == "Data: 01/12/2026" and ws["A4"].value == "Equipe Auditora: Equipe Teste"
    assert "ACME Laudo" in ws["A5"].value
    seen = set()
    for row in range(7, ws.max_row + 1):
        v = ws.cell(row, 1).value
        m = TASK_RE.match(v) if isinstance(v, str) else None
        if not m:
            continue
        seen.add(m.group(1))
        marks = [ws.cell(row, col).value for col in range(11, 15)]
        assert marks.count("X") == 1, (m.group(1), marks)  # exatamente um resultado por tarefa
        assert ws.cell(row, 9).value and ws.cell(row, 10).value and ws.cell(row, 15).value
    assert seen == set(catalog.tasks())  # inclui as tarefas que a planilha-modelo não tinha (PO.2.1)

    det = wb["Detalhe por critério"]
    assert det.max_row - 1 == sum(len(t["criteria"]) for t in catalog.tasks().values())
    assert {det.cell(r, 7).value for r in range(2, det.max_row + 1)} <= {"Conforme", "Parcial", "Não conforme", "Não se aplica"}

    graf = next(ws for ws in wb.worksheets if ws.title.startswith("Gr"))
    assert str(graf["F10"].value).startswith("=COUNTIF(Checklist!") and graf._charts
    assert all(ws._charts for ws in wb.worksheets[1:5])


def test_laudo_sem_analise_marca_nao_atende():
    aid = c.post("/api/assessments", json={"org_name": "Vazia"}).json()["id"]
    wb = load_workbook(io.BytesIO(c.get(f"/api/assessments/{aid}/report.xlsx").content))
    ws = wb["Checklist"]
    assert ws["M8"].value == "X" and ws["L8"].value is None  # o X que veio na planilha-modelo foi limpo
