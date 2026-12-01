"""Gera catalog/ssdf-1.1/catalog.json e criteria.json.

Uso:
    python tools/build_catalog.py                         # a partir de ssdf_seed.py
    python tools/build_catalog.py --xlsx ../../catalog/source/ssdf-1.1.xlsx
        # sobrescreve texto oficial e exemplos de implementação com a planilha do NIST
        # (https://csrc.nist.gov/pubs/sp/800/218/final -> "SSDF table (xlsx)")
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ssdf_seed as seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "catalog" / "ssdf-1.1"
ID_RE = re.compile(r"\b(PO|PS|PW|RV)\.(\d+)(?:\.(\d+))?\b")


def read_xlsx(path: Path) -> dict:
    """Lê a planilha oficial. Colunas esperadas: Practices | Tasks | Notional Implementation Examples | References.
    Devolve {task_id: {"text":..., "examples": [...], "references": [...]}} ignorando tarefas movidas."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out: dict = {}
    for ws in wb.worksheets:
        header = None
        for row in ws.iter_rows(values_only=True):
            cells = [str(c).strip() if c is not None else "" for c in row]
            low = [c.lower() for c in cells]
            if header is None:
                if any("task" in c for c in low):
                    header = {name: next((i for i, c in enumerate(low) if name in c), None)
                              for name in ("task", "example", "reference")}
                continue
            ti = header["task"]
            if ti is None or ti >= len(cells):
                continue
            m = re.match(r"^\s*((?:PO|PS|PW|RV)\.\d+\.\d+)\s*:\s*(.+)$", cells[ti], re.S)
            if not m or "moved to" in m.group(2).lower():
                continue
            ex_i, ref_i = header["example"], header["reference"]
            examples = [e.strip() for e in re.split(r"\n+", cells[ex_i]) if e.strip()] if ex_i is not None and ex_i < len(cells) else []
            refs = [r.strip() for r in re.split(r"\n+", cells[ref_i]) if r.strip()] if ref_i is not None and ref_i < len(cells) else []
            out[m.group(1)] = {"text": " ".join(m.group(2).split()), "examples": examples, "references": refs}
    return out


def build(xlsx: Path | None = None) -> dict:
    official = read_xlsx(xlsx) if xlsx else {}
    groups = []
    for gid, gname, gpt in seed.GROUPS:
        practices = []
        for pid, pname, ppt in seed.PRACTICES:
            if not pid.startswith(gid + "."):
                continue
            tasks = []
            for tid, (text, tpt, kw, crit) in seed.TASKS.items():
                if not tid.startswith(pid + "."):
                    continue
                o = official.get(tid, {})
                types = sorted({t for _, t in crit})
                tasks.append({"id": tid, "text": o.get("text", text), "name_pt": tpt, "keywords": kw,
                              "examples": o.get("examples", []), "references": o.get("references", []),
                              "expected_evidence": types})
            practices.append({"id": pid, "name": pname, "name_pt": ppt, "tasks": tasks})
        groups.append({"id": gid, "name": gname, "name_pt": gpt, "practices": practices})
    n_p = sum(len(g["practices"]) for g in groups)
    n_t = sum(len(p["tasks"]) for g in groups for p in g["practices"])
    assert (n_p, n_t) == (19, 42), (n_p, n_t)
    if official:
        missing = set(seed.TASKS) - set(official)
        if missing:
            print("Aviso: tarefas não encontradas na planilha:", sorted(missing))
    return {"framework": "NIST SP 800-218", "version": "1.1", "source": "https://csrc.nist.gov/pubs/sp/800/218/final",
            "text_from": "xlsx oficial" if official else "transcrição da publicação (conferir com o xlsx)",
            "counts": {"groups": 4, "practices": n_p, "tasks": n_t}, "groups": groups}


def criteria() -> dict:
    return {"status": "RASCUNHO - revisar com especialista",
            "evidence_types": {"documento": "Política, procedimento, padrão ou desenho",
                               "artefato": "Artefato técnico: SBOM, SARIF, YAML de pipeline, configuração",
                               "registro": "Registro de execução com data e resultado: log, ata, relatório"},
            "tasks": {tid: [{"id": f"{tid}-C{i}", "text": c, "evidence": t} for i, (c, t) in enumerate(crit, 1)]
                      for tid, (_, _, _, crit) in seed.TASKS.items()}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", type=Path)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cat = build(a.xlsx)
    (OUT / "catalog.json").write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "criteria.json").write_text(json.dumps(criteria(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {cat['counts']} -> {OUT}")
