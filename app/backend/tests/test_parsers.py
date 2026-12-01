import json
from pathlib import Path

from app.ingestion.chunking import chunk
from app.ingestion.extract import extract

SAMPLES = Path(__file__).resolve().parents[3] / "samples"


def test_sbom_cyclonedx():
    parser, cls, meta, pages = extract("x.cdx.json", (SAMPLES / "sbom_exemplo.cdx.json").read_bytes())
    assert (parser, cls) == ("sbom", "artefato") and meta["components"] == 6 and "express" in pages[0][1]


def test_spdx():
    doc = {"spdxVersion": "SPDX-2.3", "name": "app", "creationInfo": {"created": "2026-01-01T00:00:00Z", "creators": ["Tool: syft"]},
           "packages": [{"name": "requests", "versionInfo": "2.32.0", "licenseConcluded": "Apache-2.0"}]}
    parser, _, meta, _ = extract("app.spdx.json", json.dumps(doc).encode())
    assert parser == "sbom" and meta["format"] == "SPDX"


def test_sarif_vira_registro_com_data():
    parser, cls, meta, pages = extract("r.sarif", (SAMPLES / "resultado_sast.sarif").read_bytes())
    assert (parser, cls) == ("sarif", "registro") and meta["results"] == 2 and meta["date"].startswith("2026-11-21")


def test_pipeline_identifica_ferramentas():
    parser, cls, meta, _ = extract("ci.yml", (SAMPLES / "pipeline_ci.yml").read_bytes())
    assert parser == "pipeline"
    tools = " ".join(meta["security_tools"])
    for t in ("Semgrep", "Trivy", "Gitleaks", "Syft", "Cosign"):
        assert t in tools


def test_docx_e_chunking():
    _, _, _, pages = extract("p.docx", (SAMPLES / "politica_sdlc_acme.docx").read_bytes())
    parts = chunk(pages, 600)
    assert len(parts) > 3 and all(len(t) <= 800 for _, t in parts)


def test_formato_nao_suportado():
    import pytest
    from app.ingestion.extract import UnsupportedFile
    with pytest.raises(UnsupportedFile):
        extract("a.exe", b"x")
