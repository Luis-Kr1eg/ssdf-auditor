"""Acesso ao catálogo SSDF (catalog.json) e aos critérios (criteria.json)."""
import json
from functools import lru_cache

from . import config


@lru_cache
def load() -> dict:
    cat = json.loads((config.CATALOG_DIR / "catalog.json").read_text(encoding="utf-8"))
    crit = json.loads((config.CATALOG_DIR / "criteria.json").read_text(encoding="utf-8"))["tasks"]
    tasks = {}
    for g in cat["groups"]:
        for p in g["practices"]:
            for t in p["tasks"]:
                tasks[t["id"]] = {**t, "group": g["id"], "group_name": g["name_pt"], "practice": p["id"],
                                  "practice_name": p["name"], "practice_name_pt": p["name_pt"], "criteria": crit.get(t["id"], [])}
    return {"meta": {k: cat[k] for k in ("framework", "version", "source", "text_from", "counts")},
            "groups": cat["groups"], "tasks": tasks}


def tasks() -> dict:
    return load()["tasks"]


def task(tid: str) -> dict:
    return load()["tasks"][tid]
