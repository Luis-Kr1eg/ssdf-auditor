from app import catalog


def test_contagem_oficial_ssdf_11():
    c = catalog.load()
    assert c["meta"]["counts"] == {"groups": 4, "practices": 19, "tasks": 42}
    assert {t["group"] for t in c["tasks"].values()} == {"PO", "PS", "PW", "RV"}
    assert "PW.3.1" not in c["tasks"] and "PW.4.3" not in c["tasks"]  # tarefas movidas na v1.1


def test_criterios_por_tarefa():
    for t in catalog.tasks().values():
        assert 3 <= len(t["criteria"]) <= 6
        assert all(c["evidence"] in {"documento", "artefato", "registro"} for c in t["criteria"])
