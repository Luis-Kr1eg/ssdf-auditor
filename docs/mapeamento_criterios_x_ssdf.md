# Mapeamento critérios × SSDF 1.1

Gerado de `catalog/ssdf-1.1/`. Critérios em **rascunho**: revisar com especialista.

## PO · Prepare the Organization (Preparar a organização)

### PO.1 · Define Security Requirements for Software Development

**PO.1.1** Requisitos de segurança da infraestrutura e dos processos de desenvolvimento  
_Identify and document all security requirements for the organization's software development infrastructures and processes, and maintain the requirements over time._

- `PO.1.1-C1` Existe documento que lista os requisitos de segurança da infraestrutura e dos processos de desenvolvimento. — evidência: documento
- `PO.1.1-C2` Os requisitos citam fontes (leis, normas, contratos ou políticas internas). — evidência: documento
- `PO.1.1-C3` Há registro de revisão periódica dos requisitos, com data. — evidência: registro

**PO.1.2** Requisitos de segurança do software desenvolvido  
_Identify and document all security requirements for organization-developed software to meet, and maintain the requirements over time._

- `PO.1.2-C1` Existe documento com os requisitos de segurança que o software desenvolvido deve atender. — evidência: documento
- `PO.1.2-C2` Os requisitos são verificáveis (ex.: baseados em OWASP ASVS ou equivalente). — evidência: documento
- `PO.1.2-C3` Há registro de atualização dos requisitos ao longo do tempo, com data. — evidência: registro

**PO.1.3** Comunicar requisitos a terceiros fornecedores  
_Communicate requirements to all third parties who will provide commercial software components to the organization for reuse by the organization's own software. [Formerly PW.3.1]_

- `PO.1.3-C1` Contratos ou acordos com fornecedores incluem requisitos de segurança. — evidência: documento
- `PO.1.3-C2` Há processo para comunicar os requisitos aos fornecedores de componentes. — evidência: documento
- `PO.1.3-C3` Há registro de que os requisitos foram enviados ou aceitos por fornecedor. — evidência: registro


### PO.2 · Implement Roles and Responsibilities

**PO.2.1** Papéis e responsabilidades no SDLC  
_Create new roles and alter responsibilities for existing roles as needed to encompass all parts of the SDLC. Periodically review and maintain the defined roles and responsibilities, updating them as needed._

- `PO.2.1-C1` Existe definição formal de papéis e responsabilidades de segurança no SDLC (ex.: matriz RACI). — evidência: documento
- `PO.2.1-C2` Os papéis cobrem todas as fases do SDLC, inclusive resposta a vulnerabilidades. — evidência: documento
- `PO.2.1-C3` Há registro de revisão periódica dos papéis, com data. — evidência: registro

**PO.2.2** Treinamento por papel em desenvolvimento seguro  
_Provide role-based training for all personnel with responsibilities that contribute to secure development. Periodically review personnel proficiency and role-based training, and update the training as needed._

- `PO.2.2-C1` Existe plano de treinamento em desenvolvimento seguro por papel. — evidência: documento
- `PO.2.2-C2` Há registro de participação nos treinamentos, com data. — evidência: registro
- `PO.2.2-C3` A proficiência é avaliada e o treinamento é atualizado periodicamente. — evidência: registro

**PO.2.3** Comprometimento da alta direção  
_Obtain upper management or authorizing official commitment to secure development, and convey that commitment to all with development-related roles and responsibilities._

- `PO.2.3-C1` A política de desenvolvimento seguro é aprovada pela alta direção. — evidência: documento
- `PO.2.3-C2` O comprometimento foi comunicado às equipes de desenvolvimento. — evidência: registro
- `PO.2.3-C3` Há recursos ou responsáveis designados pela direção para o programa. — evidência: documento


### PO.3 · Implement Supporting Toolchains

**PO.3.1** Especificar as ferramentas da cadeia  
_Specify which tools or tool types must or should be included in each toolchain to mitigate identified risks, as well as how the toolchain components are to be integrated with each other._

- `PO.3.1-C1` Existe documento que define as ferramentas obrigatórias da cadeia (SAST, SCA, segredos etc.). — evidência: documento
- `PO.3.1-C2` O pipeline integra as ferramentas definidas. — evidência: artefato
- `PO.3.1-C3` A escolha das ferramentas é ligada aos riscos identificados. — evidência: documento

**PO.3.2** Operar a cadeia de ferramentas com segurança  
_Follow recommended security practices to deploy, operate, and maintain tools and toolchains._

- `PO.3.2-C1` Há procedimento para instalar, atualizar e manter as ferramentas da cadeia. — evidência: documento
- `PO.3.2-C2` O pipeline usa permissões mínimas e segredos protegidos. — evidência: artefato
- `PO.3.2-C3` Há registro de atualização das ferramentas, com data. — evidência: registro

**PO.3.3** Ferramentas geram artefatos de evidência  
_Configure tools to generate artifacts of their support of secure software development practices as defined by the organization._

- `PO.3.3-C1` As ferramentas geram relatórios em formato padrão (ex.: SARIF, SBOM). — evidência: artefato
- `PO.3.3-C2` Os artefatos são guardados (ex.: upload de artefato no pipeline). — evidência: artefato
- `PO.3.3-C3` Existe artefato gerado recentemente, com data e resultado. — evidência: registro


### PO.4 · Define and Use Criteria for Software Security Checks

**PO.4.1** Critérios para verificações de segurança  
_Define criteria for software security checks and track throughout the SDLC._

- `PO.4.1-C1` Existem critérios definidos para as verificações (ex.: bloquear severidade alta). — evidência: documento
- `PO.4.1-C2` Os critérios são aplicados automaticamente no pipeline (gate). — evidência: artefato
- `PO.4.1-C3` Há acompanhamento dos critérios ao longo do SDLC. — evidência: registro

**PO.4.2** Coletar e proteger a informação dos critérios  
_Implement processes, mechanisms, etc. to gather and safeguard the necessary information in support of the criteria._

- `PO.4.2-C1` Há mecanismo que coleta os resultados das verificações. — evidência: artefato
- `PO.4.2-C2` Os resultados são armazenados com proteção e retenção definidas. — evidência: documento
- `PO.4.2-C3` Há painel ou relatório que consolida os resultados. — evidência: registro


### PO.5 · Implement and Maintain Secure Environments for Software Development

**PO.5.1** Separar e proteger os ambientes  
_Separate and protect each environment involved in software development._

- `PO.5.1-C1` Ambientes de desenvolvimento, teste e produção são separados. — evidência: documento
- `PO.5.1-C2` O acesso a cada ambiente segue o menor privilégio, com MFA. — evidência: documento
- `PO.5.1-C3` Há registro de monitoramento ou revisão de acesso aos ambientes. — evidência: registro

**PO.5.2** Proteger as estações de desenvolvimento  
_Secure and harden development endpoints (i.e., endpoints for software designers, developers, testers, builders, etc.) to perform development-related tasks using a risk-based approach._

- `PO.5.2-C1` Existe padrão de hardening das estações de desenvolvimento. — evidência: documento
- `PO.5.2-C2` As estações têm proteção (EDR, criptografia de disco, atualização). — evidência: artefato
- `PO.5.2-C3` Há registro de conformidade das estações, com data. — evidência: registro

## PS · Protect Software (Proteger o software)

### PS.1 · Protect All Forms of Code from Unauthorized Access and Tampering

**PS.1.1** Proteger o código com menor privilégio  
_Store all forms of code – including source code, executable code, and configuration-as-code – based on the principle of least privilege so that only authorized personnel, tools, services, etc. have access._

- `PS.1.1-C1` O código fica em repositório com acesso restrito por menor privilégio. — evidência: documento
- `PS.1.1-C2` Há proteção de branch (revisão obrigatória, sem push direto). — evidência: artefato
- `PS.1.1-C3` Há registro de revisão dos acessos ao repositório, com data. — evidência: registro


### PS.2 · Provide a Mechanism for Verifying Software Release Integrity

**PS.2.1** Informação de integridade para quem adquire  
_Make software integrity verification information available to software acquirers._

- `PS.2.1-C1` As versões publicadas têm hash ou assinatura digital. — evidência: artefato
- `PS.2.1-C2` A informação de verificação é disponibilizada aos clientes. — evidência: documento
- `PS.2.1-C3` Há registro de assinatura de uma versão recente, com data. — evidência: registro


### PS.3 · Archive and Protect Each Software Release

**PS.3.1** Arquivar cada versão com segurança  
_Securely archive the necessary files and supporting data (e.g., integrity verification information, provenance data) to be retained for each software release._

- `PS.3.1-C1` Existe procedimento de arquivamento de cada versão. — evidência: documento
- `PS.3.1-C2` O arquivo inclui dados de integridade e proveniência. — evidência: artefato
- `PS.3.1-C3` Há registro de versão arquivada, com data. — evidência: registro

**PS.3.2** Proveniência e SBOM de cada versão  
_Collect, safeguard, maintain, and share provenance data for all components of each software release (e.g., in a software bill of materials [SBOM])._

- `PS.3.2-C1` Existe SBOM (CycloneDX ou SPDX) da versão. — evidência: artefato
- `PS.3.2-C2` O SBOM é gerado automaticamente no pipeline. — evidência: artefato
- `PS.3.2-C3` O SBOM é mantido e compartilhado quando solicitado. — evidência: documento

## PW · Produce Well-Secured Software (Produzir software bem protegido)

### PW.1 · Design Software to Meet Security Requirements and Mitigate Security Risks

**PW.1.1** Modelagem de ameaças e riscos  
_Use forms of risk modeling – such as threat modeling, attack modeling, or attack surface mapping – to help assess the security risk for the software._

- `PW.1.1-C1` Existe método definido de modelagem de ameaças (ex.: STRIDE). — evidência: documento
- `PW.1.1-C2` Há modelo de ameaças do sistema, com data. — evidência: registro
- `PW.1.1-C3` Os riscos do modelo geram requisitos ou mitigações. — evidência: documento

**PW.1.2** Rastrear requisitos, riscos e decisões de projeto  
_Track and maintain the software's security requirements, risks, and design decisions._

- `PW.1.2-C1` Requisitos e riscos de segurança são rastreados (ex.: no backlog). — evidência: registro
- `PW.1.2-C2` Decisões de projeto de segurança são registradas (ex.: ADR). — evidência: documento
- `PW.1.2-C3` Os registros são mantidos atualizados. — evidência: registro

**PW.1.3** Usar serviços de segurança padronizados  
_Where appropriate, build in support for using standardized security features and services (e.g., enabling software to integrate with existing log management, identity management, access control, and vulnerability management systems) instead of creating proprietary implementations of security features and services. [Formerly PW.4.3]_

- `PW.1.3-C1` O software usa serviços padronizados de identidade (ex.: SSO, OIDC). — evidência: documento
- `PW.1.3-C2` Os logs são integrados à gestão centralizada. — evidência: artefato
- `PW.1.3-C3` Há diretriz que proíbe implementação própria de criptografia ou autenticação. — evidência: documento


### PW.2 · Review the Software Design to Verify Compliance with Security Requirements and Risk Information

**PW.2.1** Revisão independente do projeto  
_Have 1) a qualified person (or people) who were not involved with the design and/or 2) automated processes instantiated in the toolchain review the software design to confirm and enforce that it meets all of the security requirements and satisfactorily addresses the identified risk information._

- `PW.2.1-C1` Existe processo de revisão de segurança do projeto. — evidência: documento
- `PW.2.1-C2` O revisor não participou do projeto, ou a revisão é automatizada. — evidência: documento
- `PW.2.1-C3` Há registro de revisão de projeto, com data e resultado. — evidência: registro


### PW.4 · Reuse Existing, Well-Secured Software When Feasible Instead of Duplicating Functionality

**PW.4.1** Adquirir componentes de terceiros bem protegidos  
_Acquire and maintain well-secured software components (e.g., software libraries, modules, middleware, frameworks) from commercial, open-source, and other third-party developers for use by the organization's software._

- `PW.4.1-C1` Existe critério para escolher componentes de terceiros. — evidência: documento
- `PW.4.1-C2` As dependências vêm de fontes confiáveis (registro aprovado ou espelho). — evidência: artefato
- `PW.4.1-C3` As dependências são mantidas atualizadas (ex.: Dependabot, Renovate). — evidência: artefato

**PW.4.2** Componentes internos bem protegidos  
_Create and maintain well-secured software components in-house following SDLC processes to meet common internal software development needs that cannot be better met by third-party software components._

- `PW.4.2-C1` Componentes internos seguem o mesmo SDLC seguro. — evidência: documento
- `PW.4.2-C2` Há catálogo ou repositório dos componentes internos. — evidência: documento
- `PW.4.2-C3` Há registro de manutenção dos componentes internos. — evidência: registro

**PW.4.4** Verificar componentes de terceiros  
_Verify that acquired commercial, open-source, and all other third-party software components comply with the requirements, as defined by the organization, throughout their life cycles._

- `PW.4.4-C1` O pipeline executa análise de composição (SCA) das dependências. — evidência: artefato
- `PW.4.4-C2` Há resultado de SCA recente, com data e achados. — evidência: registro
- `PW.4.4-C3` Há critério para tratar componentes vulneráveis ou fora de suporte. — evidência: documento


### PW.5 · Create Source Code by Adhering to Secure Coding Practices

**PW.5.1** Práticas de codificação segura  
_Follow all secure coding practices that are appropriate to the development languages and environment to meet the organization's requirements._

- `PW.5.1-C1` Existe padrão de codificação segura por linguagem. — evidência: documento
- `PW.5.1-C2` O padrão é aplicado por ferramenta (linter ou SAST). — evidência: artefato
- `PW.5.1-C3` Os desenvolvedores conhecem o padrão (treinamento ou checklist). — evidência: registro


### PW.6 · Configure the Compilation, Interpreter, and Build Processes to Improve Executable Security

**PW.6.1** Ferramentas de build com recursos de segurança  
_Use compiler, interpreter, and build tools that offer features to improve executable security._

- `PW.6.1-C1` As versões de compilador e interpretador são suportadas. — evidência: documento
- `PW.6.1-C2` O build usa recursos de segurança das ferramentas. — evidência: artefato
- `PW.6.1-C3` Há registro de atualização das ferramentas de build. — evidência: registro

**PW.6.2** Configurações aprovadas de build  
_Determine which compiler, interpreter, and build tool features should be used and how each should be configured, then implement and use the approved configurations._

- `PW.6.2-C1` Existe documento das configurações de build aprovadas. — evidência: documento
- `PW.6.2-C2` O pipeline aplica as configurações aprovadas. — evidência: artefato
- `PW.6.2-C3` Desvios são registrados e aprovados. — evidência: registro


### PW.7 · Review and/or Analyze Human-Readable Code to Identify Vulnerabilities and Verify Compliance with Security Requirements

**PW.7.1** Definir revisão e análise de código  
_Determine whether code review (a person looks directly at the code to find issues) and/or code analysis (tools are used to find issues in code, either in a fully automated way or in conjunction with a person) should be used, as defined by the organization._

- `PW.7.1-C1` Existe política que define quando usar revisão manual e análise automática. — evidência: documento
- `PW.7.1-C2` A política considera o risco do código. — evidência: documento
- `PW.7.1-C3` O pipeline executa análise estática. — evidência: artefato

**PW.7.2** Executar revisão e triar achados  
_Perform the code review and/or code analysis based on the organization's secure coding standards, and record and triage all discovered issues and recommended remediations in the development team's workflow or issue tracking system._

- `PW.7.2-C1` Há registro de revisão de código (pull request aprovado), com data. — evidência: registro
- `PW.7.2-C2` Há resultado de análise estática (ex.: SARIF), com data e achados. — evidência: registro
- `PW.7.2-C3` Os achados são registrados e triados no sistema de issues. — evidência: registro


### PW.8 · Test Executable Code to Identify Vulnerabilities and Verify Compliance with Security Requirements

**PW.8.1** Definir os testes do executável  
_Determine whether executable code testing should be performed to find vulnerabilities not identified by previous reviews, analysis, or testing and, if so, which types of testing should be used._

- `PW.8.1-C1` Existe definição dos tipos de teste de segurança (DAST, fuzzing, pentest). — evidência: documento
- `PW.8.1-C2` A definição considera o risco do software. — evidência: documento
- `PW.8.1-C3` Os testes definidos estão no pipeline ou no calendário. — evidência: artefato

**PW.8.2** Executar e documentar os testes  
_Scope the testing, design the tests, perform the testing, and document the results, including recording and triaging all discovered issues and recommended remediations in the development team's workflow or issue tracking system._

- `PW.8.2-C1` Há relatório de teste de segurança com escopo definido. — evidência: registro
- `PW.8.2-C2` O relatório tem data e resultados. — evidência: registro
- `PW.8.2-C3` Os achados são registrados e triados. — evidência: registro


### PW.9 · Configure Software to Have Secure Settings by Default

**PW.9.1** Definir a linha de base segura  
_Define a secure baseline by determining how to configure each setting that has an effect on security or a security-related setting so that the default settings are secure and do not weaken the security functions provided by the platform, network infrastructure, or services._

- `PW.9.1-C1` Existe linha de base de configuração segura. — evidência: documento
- `PW.9.1-C2` Os padrões não enfraquecem a segurança da plataforma. — evidência: documento
- `PW.9.1-C3` A linha de base é revisada periodicamente. — evidência: registro

**PW.9.2** Aplicar e documentar as configurações padrão  
_Implement the default settings (or groups of default settings, if applicable), and document each setting for software administrators._

- `PW.9.2-C1` O software vem com as configurações seguras aplicadas. — evidência: artefato
- `PW.9.2-C2` Existe documentação das configurações para administradores. — evidência: documento
- `PW.9.2-C3` Há verificação automática das configurações. — evidência: artefato

## RV · Respond to Vulnerabilities (Responder a vulnerabilidades)

### RV.1 · Identify and Confirm Vulnerabilities on an Ongoing Basis

**RV.1.1** Coletar informações sobre vulnerabilidades  
_Gather information from software acquirers, users, and public sources on potential vulnerabilities in the software and third-party components that the software uses, and investigate all credible reports._

- `RV.1.1-C1` Há monitoramento de fontes públicas de vulnerabilidades (CVE, avisos). — evidência: artefato
- `RV.1.1-C2` Há canal para clientes e usuários relatarem vulnerabilidades. — evidência: documento
- `RV.1.1-C3` Há registro de investigação de relato, com data e resultado. — evidência: registro

**RV.1.2** Revisar o código em busca de vulnerabilidades  
_Review, analyze, and/or test the software's code to identify or confirm the presence of previously undetected vulnerabilities._

- `RV.1.2-C1` Há varredura periódica do código em produção. — evidência: artefato
- `RV.1.2-C2` Há registro de varredura recente, com data e resultado. — evidência: registro
- `RV.1.2-C3` Vulnerabilidades novas são confirmadas antes da correção. — evidência: registro

**RV.1.3** Política de divulgação de vulnerabilidades  
_Have a policy that addresses vulnerability disclosure and remediation, and implement the roles, responsibilities, and processes needed to support that policy._

- `RV.1.3-C1` Existe política de divulgação e correção de vulnerabilidades. — evidência: documento
- `RV.1.3-C2` Há papéis definidos (ex.: PSIRT) para a política. — evidência: documento
- `RV.1.3-C3` A política é pública (ex.: security.txt). — evidência: artefato


### RV.2 · Assess, Prioritize, and Remediate Vulnerabilities

**RV.2.1** Analisar o risco de cada vulnerabilidade  
_Analyze each vulnerability to gather sufficient information about risk to plan its remediation or other risk response._

- `RV.2.1-C1` Cada vulnerabilidade recebe análise de risco (ex.: CVSS). — evidência: registro
- `RV.2.1-C2` A análise considera impacto e explorabilidade. — evidência: documento
- `RV.2.1-C3` Há registro da análise, com data. — evidência: registro

**RV.2.2** Planejar e aplicar a resposta  
_Plan and implement risk responses for vulnerabilities._

- `RV.2.2-C1` Existem prazos de correção por severidade (SLA). — evidência: documento
- `RV.2.2-C2` Há registro de correção aplicada, com data. — evidência: registro
- `RV.2.2-C3` Aceite de risco é formal e aprovado. — evidência: registro


### RV.3 · Analyze Vulnerabilities to Identify Their Root Causes

**RV.3.1** Analisar a causa raiz  
_Analyze identified vulnerabilities to determine their root causes._

- `RV.3.1-C1` Existe processo de análise de causa raiz. — evidência: documento
- `RV.3.1-C2` Há registro de análise de causa raiz, com data. — evidência: registro
- `RV.3.1-C3` A análise gera ação corretiva. — evidência: registro

**RV.3.2** Identificar padrões nas causas raiz  
_Analyze the root causes over time to identify patterns, such as a particular secure coding practice not being followed consistently._

- `RV.3.2-C1` As causas raiz são consolidadas ao longo do tempo. — evidência: registro
- `RV.3.2-C2` Há análise periódica de padrões, com data. — evidência: registro
- `RV.3.2-C3` Os padrões geram melhorias (ex.: treinamento). — evidência: documento

**RV.3.3** Erradicar classes de vulnerabilidades  
_Review the software for similar vulnerabilities to eradicate a class of vulnerabilities, and proactively fix them rather than waiting for external reports._

- `RV.3.3-C1` Após uma vulnerabilidade, há busca por casos similares. — evidência: registro
- `RV.3.3-C2` Regras novas são criadas nas ferramentas (ex.: regra SAST). — evidência: artefato
- `RV.3.3-C3` Há registro de correção proativa, com data. — evidência: registro

**RV.3.4** Atualizar o SDLC a partir das causas raiz  
_Review the SDLC process, and update it if appropriate to prevent (or reduce the likelihood of) the root cause recurring in updated software or in new software that is created._

- `RV.3.4-C1` O SDLC é revisado após análises de causa raiz. — evidência: registro
- `RV.3.4-C2` Há versão atualizada do processo, com data. — evidência: documento
- `RV.3.4-C3` As mudanças são comunicadas às equipes. — evidência: registro
