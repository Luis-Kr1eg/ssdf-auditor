"""SBOM em JSON: CycloneDX (bomFormat) ou SPDX (spdxVersion). Gera um resumo textual pesquisável."""


def is_sbom(obj) -> bool:
    return isinstance(obj, dict) and (obj.get("bomFormat") == "CycloneDX" or "spdxVersion" in obj)


def parse(obj: dict):
    if obj.get("bomFormat") == "CycloneDX":
        md = obj.get("metadata", {}) or {}
        tools = md.get("tools", [])
        if isinstance(tools, dict):
            tools = tools.get("components", [])
        tool = ", ".join(f"{t.get('name', '')} {t.get('version', '')}".strip() for t in tools) or "não informada"
        comps = obj.get("components", []) or []
        subject = (md.get("component") or {}).get("name", "não informado")
        date = md.get("timestamp", "")
        lines = [f"SBOM (software bill of materials) CycloneDX {obj.get('specVersion', '')} do software {subject}.",
                 f"Gerado em {date or 'data não informada'} pela ferramenta {tool}.",
                 f"Lista {len(comps)} componentes de terceiros com proveniência (purl) e licença:"]
        for c in comps[:200]:
            lic = ", ".join((l.get("license") or {}).get("id", "") or (l.get("license") or {}).get("name", "") for l in c.get("licenses", []) or [])
            lines.append(f"- componente {c.get('name')} versão {c.get('version', '?')} purl {c.get('purl', '-')} licença {lic or '-'}")
        return {"format": "CycloneDX", "components": len(comps), "date": date, "tool": tool}, "\n".join(lines)
    ci = obj.get("creationInfo", {}) or {}
    pkgs = obj.get("packages", []) or []
    date = ci.get("created", "")
    lines = [f"SBOM (software bill of materials) {obj.get('spdxVersion')} do documento {obj.get('name', '')}.",
             f"Gerado em {date or 'data não informada'} por {', '.join(ci.get('creators', [])) or 'não informado'}.",
             f"Lista {len(pkgs)} pacotes com proveniência e licença:"]
    for p in pkgs[:200]:
        lines.append(f"- componente {p.get('name')} versão {p.get('versionInfo', '?')} licença {p.get('licenseConcluded', '-')}")
    return {"format": "SPDX", "components": len(pkgs), "date": date}, "\n".join(lines)
