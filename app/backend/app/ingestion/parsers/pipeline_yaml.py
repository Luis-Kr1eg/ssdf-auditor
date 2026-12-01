"""YAML de pipeline (GitHub Actions, GitLab CI). Identifica as ferramentas de segurança usadas em cada job."""

SECURITY_TOOLS = {
    "codeql": "SAST (CodeQL)", "semgrep": "SAST (Semgrep)", "sonar": "SAST (SonarQube)", "bandit": "SAST (Bandit)",
    "eslint": "linter", "trivy": "SCA e varredura de contêiner (Trivy)", "snyk": "SCA (Snyk)", "grype": "SCA (Grype)",
    "dependency-check": "SCA (OWASP Dependency-Check)", "npm audit": "SCA (npm audit)", "pip-audit": "SCA (pip-audit)",
    "dependency-review": "SCA (dependency review)", "gitleaks": "varredura de segredos (Gitleaks)",
    "trufflehog": "varredura de segredos (TruffleHog)", "syft": "geração de SBOM (Syft)", "cyclonedx": "geração de SBOM (CycloneDX)",
    "cosign": "assinatura de artefato (Cosign)", "sigstore": "assinatura de artefato (Sigstore)", "slsa": "proveniência SLSA",
    "attest": "atestado de proveniência", "zap": "DAST (OWASP ZAP)", "upload-sarif": "publicação de resultados SARIF",
    "upload-artifact": "guarda de artefatos", "sha256sum": "hash de integridade",
}


def is_pipeline(obj: dict, name: str) -> bool:
    return "jobs" in obj or "stages" in obj or ".gitlab-ci" in name or any(isinstance(v, dict) and "script" in v for v in obj.values())


def _steps_text(job) -> list[str]:
    out = []
    if not isinstance(job, dict):
        return out
    for s in job.get("steps", []) or []:
        if isinstance(s, dict):
            out.append(" ".join(str(s.get(k, "")) for k in ("name", "uses", "run")))
    for k in ("script", "before_script", "after_script"):
        v = job.get(k)
        if isinstance(v, list):
            out += [str(x) for x in v]
        elif isinstance(v, str):
            out.append(v)
    return out


def parse(obj: dict, name: str):
    platform = "GitLab CI" if "gitlab" in name or "stages" in obj else "GitHub Actions"
    jobs = obj.get("jobs") if isinstance(obj.get("jobs"), dict) else {k: v for k, v in obj.items() if isinstance(v, dict) and "script" in v}
    found, lines = {}, []
    trig = obj.get("on", obj.get(True, ""))  # PyYAML lê `on:` como True
    lines.append(f"Configuração de pipeline de CI/CD ({platform}) com {len(jobs)} jobs. Gatilhos: {trig if trig else 'não informados'}.")
    if "permissions" in obj:
        lines.append(f"O pipeline declara permissões mínimas do token: {obj['permissions']}.")
    for jname, job in jobs.items():
        text = " ".join(_steps_text(job)).lower()
        hits = sorted({label for key, label in SECURITY_TOOLS.items() if key in text})
        for h in hits:
            found.setdefault(h, []).append(jname)
        lines.append(f"Job {jname}: " + (f"executa {', '.join(hits)}." if hits else "sem ferramenta de segurança identificada."))
    if found:
        lines.append("Ferramentas de segurança integradas ao pipeline: " + "; ".join(f"{k} no job {', '.join(v)}" for k, v in found.items()) + ".")
    return {"platform": platform, "jobs": list(jobs), "security_tools": list(found)}, "\n".join(lines)
