"""SARIF 2.1 (saída padrão de SAST/SCA). Vira um registro de execução: ferramenta, data, resultados."""


def is_sarif(obj) -> bool:
    return isinstance(obj, dict) and "runs" in obj and ("sarif" in str(obj.get("$schema", "")).lower() or str(obj.get("version", "")).startswith("2."))


def parse(obj: dict):
    lines, total, dates, tools = [], 0, [], []
    for run in obj.get("runs", []):
        drv = (run.get("tool") or {}).get("driver", {})
        tool = f"{drv.get('name', 'ferramenta')} {drv.get('version', drv.get('semanticVersion', ''))}".strip()
        tools.append(tool)
        inv = (run.get("invocations") or [{}])[0]
        date = inv.get("endTimeUtc") or inv.get("startTimeUtc") or ""
        if date:
            dates.append(date)
        res = run.get("results", []) or []
        total += len(res)
        levels = {}
        for r in res:
            levels[r.get("level", "warning")] = levels.get(r.get("level", "warning"), 0) + 1
        resumo = ", ".join(f"{v} {k}" for k, v in sorted(levels.items())) or "nenhum achado"
        ok = "concluída com sucesso" if inv.get("executionSuccessful", True) else "com falha"
        lines.append(f"Relatório de análise estática (SAST) no formato SARIF. Ferramenta {tool}. "
                     f"Execução em {date or 'data não informada'} {ok}. Resultado: {len(res)} achados ({resumo}).")
        for r in res[:100]:
            loc = ((r.get("locations") or [{}])[0].get("physicalLocation") or {})
            f = (loc.get("artifactLocation") or {}).get("uri", "?")
            ln = (loc.get("region") or {}).get("startLine", "?")
            msg = (r.get("message") or {}).get("text", "")
            lines.append(f"- achado {r.get('ruleId', '?')} nível {r.get('level', 'warning')} em {f}:{ln}: {msg}")
    return {"tools": tools, "results": total, "date": max(dates) if dates else ""}, "\n".join(lines)
