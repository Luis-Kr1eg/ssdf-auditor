"""Gera os documentos FICTÍCIOS de samples/ (empresa ACME Software). Lacunas propositais em PO.5.2, PW.9, RV.3."""
import json
from pathlib import Path

import docx

OUT = Path(__file__).resolve().parents[3] / "samples"
OUT.mkdir(exist_ok=True)

POLICY = [
    ("h", "Política de Desenvolvimento Seguro de Software (SDLC Seguro) - ACME Software Ltda."),
    ("p", "Documento fictício para demonstração. Versão 2.1, aprovada pela Diretoria Executiva em 10/03/2026. Próxima revisão: março de 2027."),
    ("h", "1. Comprometimento da alta direção"),
    ("p", "A Diretoria Executiva aprova esta política e designa o Gerente de Segurança de Aplicações como responsável pelo programa de desenvolvimento seguro, com orçamento anual próprio."),
    ("p", "O comprometimento da direção foi comunicado a todas as equipes de desenvolvimento no comunicado interno de 15/03/2026."),
    ("h", "2. Requisitos de segurança"),
    ("p", "Os requisitos de segurança da infraestrutura e dos processos de desenvolvimento estão listados no Anexo A e derivam da LGPD, da ISO/IEC 27001 e de contratos com clientes."),
    ("p", "Os requisitos de segurança do software desenvolvido seguem o OWASP ASVS nível 2 e são verificáveis por testes automatizados."),
    ("p", "Os requisitos são revisados anualmente pelo comitê de segurança; a última revisão ocorreu em 10/03/2026 com resultado aprovado."),
    ("p", "Os contratos com fornecedores de componentes comerciais incluem cláusula com requisitos de segurança e prazo de correção de vulnerabilidades."),
    ("h", "3. Papéis e responsabilidades"),
    ("p", "A matriz RACI do Anexo B define os papéis de segurança em todas as fases do SDLC: requisitos, projeto, codificação, testes, liberação e resposta a vulnerabilidades. Cada equipe tem um security champion."),
    ("p", "Todo desenvolvedor conclui a trilha de treinamento em desenvolvimento seguro por papel na admissão e anualmente."),
    ("h", "4. Cadeia de ferramentas"),
    ("p", "As ferramentas obrigatórias da cadeia são: SAST com Semgrep, SCA com Trivy, varredura de segredos com Gitleaks e geração de SBOM com Syft. A escolha das ferramentas foi ligada aos riscos identificados na análise de riscos de 2026."),
    ("p", "Critério de bloqueio: o pipeline bloqueia a liberação quando houver achado de severidade alta ou crítica sem exceção aprovada (quality gate)."),
    ("h", "5. Ambientes"),
    ("p", "Os ambientes de desenvolvimento, homologação e produção são separados em contas de nuvem distintas. O acesso a cada ambiente segue o menor privilégio, com MFA obrigatório."),
    ("h", "6. Proteção do código"),
    ("p", "Todo o código-fonte e a configuração como código ficam no GitHub com acesso restrito por menor privilégio. A branch main é protegida: exige revisão obrigatória de um revisor e não permite push direto."),
    ("p", "As versões publicadas são assinadas com Cosign e o hash SHA-256 é publicado na página de releases para os clientes."),
    ("h", "7. Projeto e modelagem de ameaças"),
    ("p", "Todo sistema novo passa por modelagem de ameaças com o método STRIDE antes do desenvolvimento. Os riscos do modelo geram requisitos de segurança no backlog."),
    ("p", "Decisões de projeto de segurança são registradas como ADR (Architecture Decision Record) no repositório."),
    ("p", "O software usa o provedor corporativo de identidade via OIDC (SSO) e é proibido implementar criptografia ou autenticação própria."),
    ("h", "8. Revisão e testes"),
    ("p", "Todo pull request passa por revisão de código manual e análise estática automática. Código de alto risco (autenticação, pagamentos) exige dois revisores."),
    ("p", "Testes DAST com OWASP ZAP rodam semanalmente em homologação e um pentest externo é contratado anualmente."),
    ("h", "9. Vulnerabilidades"),
    ("p", "A política de divulgação de vulnerabilidades está publicada em security.txt. O time PSIRT recebe relatos de clientes e pesquisadores."),
    ("p", "Prazos de correção (SLA) por severidade: crítica 7 dias, alta 30 dias, média 90 dias. Cada vulnerabilidade recebe análise de risco com CVSS."),
]


def policy():
    d = docx.Document()
    for kind, text in POLICY:
        (d.add_heading(text, level=1) if kind == "h" else d.add_paragraph(text))
    t = d.add_table(rows=1, cols=3)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text, t.rows[0].cells[2].text = "Papel", "Responsabilidade", "Fase"
    for r in [("Gerente de AppSec", "Aprova exceções do quality gate", "Liberação"), ("Security champion", "Conduz modelagem de ameaças", "Projeto"),
              ("PSIRT", "Triagem de relatos de vulnerabilidades", "Resposta")]:
        c = t.add_row().cells
        c[0].text, c[1].text, c[2].text = r
    d.save(OUT / "politica_sdlc_acme.docx")


SBOM = {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
        "metadata": {"timestamp": "2026-11-20T14:02:11Z", "tools": {"components": [{"name": "syft", "version": "1.18.0"}]},
                     "component": {"name": "acme-portal", "version": "3.4.0", "type": "application"}},
        "components": [{"type": "library", "name": n, "version": v, "purl": f"pkg:npm/{n}@{v}", "licenses": [{"license": {"id": l}}]}
                       for n, v, l in [("express", "4.21.2", "MIT"), ("jsonwebtoken", "9.0.2", "MIT"), ("helmet", "8.0.0", "MIT"),
                                       ("pg", "8.13.1", "MIT"), ("zod", "3.24.1", "MIT"), ("lodash", "4.17.21", "MIT")]]}

SARIF = {"$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0", "runs": [{
    "tool": {"driver": {"name": "Semgrep", "version": "1.99.0"}},
    "invocations": [{"executionSuccessful": True, "startTimeUtc": "2026-11-21T09:00:00Z", "endTimeUtc": "2026-11-21T09:03:12Z"}],
    "results": [
        {"ruleId": "javascript.express.security.audit.xss.direct-response-write", "level": "error", "message": {"text": "Possível XSS: dado do usuário escrito direto na resposta."},
         "locations": [{"physicalLocation": {"artifactLocation": {"uri": "src/routes/search.js"}, "region": {"startLine": 42}}}]},
        {"ruleId": "javascript.jwt.security.jwt-none-alg", "level": "warning", "message": {"text": "Verifique se o algoritmo do JWT é fixado."},
         "locations": [{"physicalLocation": {"artifactLocation": {"uri": "src/auth/token.js"}, "region": {"startLine": 17}}}]}]}]}

PIPELINE = """name: ci-seguranca
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
  security-events: write
jobs:
  sast:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Semgrep (SAST)
        run: semgrep scan --config p/owasp-top-ten --sarif -o semgrep.sarif --error --severity ERROR
      - uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: semgrep.sarif
  sca:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Trivy (SCA)
        run: trivy fs --severity HIGH,CRITICAL --exit-code 1 .
      - name: Gitleaks (segredos)
        run: gitleaks detect --redact
  sbom-e-assinatura:
    needs: [sast, sca]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Gerar SBOM com Syft
        run: syft . -o cyclonedx-json > sbom.cdx.json
      - name: Assinar com Cosign
        run: cosign sign-blob --yes sbom.cdx.json > sbom.sig && sha256sum dist/* > SHA256SUMS
      - uses: actions/upload-artifact@v4
        with:
          name: release-evidencias
          path: |
            sbom.cdx.json
            sbom.sig
            SHA256SUMS
"""

CODE_REVIEW = """Registro de revisão de código - acme-portal (exportado do GitHub, fictício)

PR #482 "Corrige validação de entrada na busca" - aberto em 2026-11-18 por dev.ana
Revisor: dev.bruno (security champion). Status: approved em 2026-11-19. Resultado: merged na main após 2 comentários resolvidos.
Achado da revisão: saída da busca sem escape (XSS). Triagem: issue SEC-311 aberta com severidade alta, corrigida em 2026-11-20.

PR #487 "Atualiza jsonwebtoken para 9.0.2" - aberto em 2026-11-21 por dependabot
Revisor: dev.carla. Status: approved em 2026-11-21. Resultado: merged. Varredura Trivy sem achados altos.
"""

THREAT = """Modelo de ameaças - acme-portal v3 (fictício)
Data: 05/09/2026. Método: STRIDE. Participantes: arquiteto, security champion, dev lead.
Resultado: 9 ameaças identificadas, 7 mitigadas no projeto e 2 aceitas com aprovação do Gerente de AppSec.
Ameaça T3 (Spoofing): roubo de token de sessão. Mitigação: tokens de curta duração e rotação, requisito SEC-REQ-14 criado no backlog.
Ameaça T6 (Information disclosure): logs com dados pessoais. Mitigação: mascaramento no logger central, requisito SEC-REQ-19.
Revisão do projeto de arquitetura feita por revisor independente (arquiteto de outra equipe) em 12/09/2026, resultado aprovado com 3 ressalvas.
"""

if __name__ == "__main__":
    policy()
    (OUT / "sbom_exemplo.cdx.json").write_text(json.dumps(SBOM, indent=2), encoding="utf-8")
    (OUT / "resultado_sast.sarif").write_text(json.dumps(SARIF, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "pipeline_ci.yml").write_text(PIPELINE, encoding="utf-8")
    (OUT / "registro_code_review.txt").write_text(CODE_REVIEW, encoding="utf-8")
    (OUT / "modelo_ameacas.txt").write_text(THREAT, encoding="utf-8")
    (OUT / "README.md").write_text("# Amostras FICTÍCIAS\n\nEmpresa inventada (ACME Software). Lacunas propositais em PO.5.2, PW.9 e RV.3 para exercitar a entrevista.\nGerado por `app/backend/tools/build_samples.py`.\n", encoding="utf-8")
    print("ok", sorted(p.name for p in OUT.iterdir()))
