# auditor-ssdf

Protótipo acadêmico de **autoavaliação e preparação para auditoria NIST SP 800-218 (SSDF) v1.1**, assistida por IA.
Inspirado no [auditor ISO 22301](https://github.com/natanramos252/auditor), adaptado para práticas de engenharia de software seguro.

> **IA só sugere, o código verifica e calcula, e o humano valida.**

## Fluxo

Dois caminhos, que podem ser combinados:

- **Enviar todos os documentos** (passos abaixo).
- **Modo entrevista**: a IA pergunta uma por uma, tarefa por tarefa, na ordem do framework. Para cada pergunta: responder (vale como declaração, teto de 50%), **anexar documentos probatórios** (a tarefa é reanalisada na hora e a citação conferida vale por inteiro) ou **pular** (a pergunta ou a tarefa inteira).

No fim, **Relatório / laudo → Baixar laudo (.xlsx)** gera a planilha no formato de `app/backend/app/reporting/templates/planilha_auditoria.xlsx`: Checklist preenchido (controles atuais, constatações, evidência objetiva, X em Atende / Parcial / Não atende / N.A., plano de ação), abas de gráficos e a aba "Detalhe por critério" no estilo do gabarito. Para mudar o layout, edite a planilha-modelo.

1. A empresa anexa evidências: PDF, DOCX, XLSX, TXT, **SBOM** (CycloneDX/SPDX), **SARIF** e **YAML de pipeline**.
2. O código extrai o texto, divide em trechos e a busca **TF-IDF** traz os trechos relevantes para cada uma das **42 tarefas**.
3. A IA avalia **critério a critério** (126 critérios) e devolve uma **citação literal**.
4. O código confere se a citação existe no documento e **descarta o que for inventado**.
5. Para tarefas parciais ou ausentes, a **entrevista**: a IA pergunta e pede o artefato. A resposta vale como **declaração** (teto de 50%).
6. O profissional **valida**; só então a tarefa conta na nota.
7. A **nota é calculada por código** e o painel mostra radar PO/PS/PW/RV, práticas, mapa de tarefas e relatório com pontos fortes, lacunas priorizadas e aviso legal.

## Rodar

**Jeito fácil (recomendado)** — só precisa do Docker instalado. O script inicia o Docker se estiver parado, cria o `app/.env`, constrói as imagens, espera o sistema responder e abre o navegador em http://localhost:8080:

```bash
./start.sh                    # Linux / macOS / WSL
start.bat                     # Windows (ou dois cliques no arquivo)
```

| Comando (Linux/macOS) | Windows | O que faz |
|---|---|---|
| `./start.sh --ollama` | `start.bat -Ollama` | liga a IA local (container Ollama) e baixa o modelo |
| `./start.sh --postgres` | `start.bat -Postgres` | usa PostgreSQL em vez de SQLite |
| `./start.sh --mock` | `start.bat -Mock` | volta ao padrão (IA mock, SQLite) |
| `./start.sh stop` | `start.bat stop` | para os containers (dados preservados) |
| `./start.sh logs` / `status` / `restart` | idem | logs, estado, reinício |
| `./start.sh reset` | `start.bat reset` | **apaga os dados** e sobe do zero |

As opções ficam salvas em `app/.env`; depois, basta rodar `./start.sh` / `start.bat` de novo.

**Docker manual**:

```bash
cd app
cp .env.example .env          # opcional
docker compose up -d --build  # http://localhost:8080
```

**Sem Docker** (desenvolvimento):

```bash
# API (Python 3.11+) — dependências em requirements.txt (raiz)
pip install -r requirements.txt
cd app/backend
uvicorn app.main:app --reload --port 8000

# Web (Node 20+), em outro terminal
cd app/frontend
npm install
npm run dev                   # http://localhost:5173 (proxy /api -> :8000)
```

Na tela inicial, **"Criar demo com documentos fictícios"** carrega a empresa inventada ACME com 6 evidências.

## Ligar a IA

Padrão: `LLM_PROVIDER=mock` (heurística determinística, sem IA, confiança baixa). Para IA local:

```bash
ollama pull qwen2.5:7b        # ou llama3.1:8b
# app/.env
LLM_PROVIDER=ollama
LLM_MODEL=qwen2.5:7b
OLLAMA_URL=http://host.docker.internal:11434   # sem Docker: http://localhost:11434
```

Servidor compatível com OpenAI (Google Gemini, LM Studio, vLLM, OpenRouter): `LLM_PROVIDER=openai`, `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `LLM_MODEL`.

Plano gratuito do Gemini (cota de ~20 chamadas por dia **por modelo**):

```bash
LLM_PROVIDER=openai
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
OPENAI_API_KEY=<chave do Google AI Studio>
LLM_MODEL=gemini-3.6-flash
LLM_FALLBACK_MODELS=gemini-3.5-flash,gemini-3.8-flash,gemini-3.1-flash-lite  # usados quando a cota acaba ou o modelo está sobrecarregado
LLM_BATCH_SIZE=6          # tarefas por chamada: 42 tarefas = 7 chamadas
LLM_CONCURRENCY=2         # chamadas simultâneas
LLM_REASONING_EFFORT=low  # menos "pensamento" = resposta mais rápida
```

Cota diária esgotada não trava mais a análise: o sistema troca de modelo na hora e, sem nenhum disponível, termina no modo sem IA e avisa na tela quais tarefas reanalisar.
A saída é forçada por **JSON schema** (`app/backend/app/llm/schemas.py`). Se a IA falhar numa tarefa, aquela tarefa cai para o mock e a tela mostra isso.

**Onde a IA entra** (todos atrás de `llm/base.py`):

| Ponto | Arquivo | O que a IA faz | O que o código garante |
|---|---|---|---|
| Avaliador | `analysis/evaluator.py`, `prompts/avaliador.md` | status por critério + citação literal | `citation_check.py` descarta citação inexistente; `evidence_type.py` classifica a evidência |
| Entrevistador | `interview/session.py`, `prompts/entrevistador.md` | perguntas de aprofundamento + artefato pedido | `planner.py` escolhe as lacunas; resposta vira declaração com teto 50% |
| Interpretador | `prompts/interpretador.md` | sugere status a partir da resposta | o profissional valida |
| Relatório | `reporting/report.py`, `prompts/relatorio.md` | redige resumo, fortes e melhorias | números já calculados; a IA não altera nota nem faixa |

## Testes e avaliação

```bash
cd app/backend
python -m pytest -q                 # 17 testes: catálogo, parsers, citação, pesos, faixas, fluxo da API
python ../../eval/run_eval.py       # recall@k, validade das citações, concordância (gold_set.jsonl)
```

Resultado com o mock nas amostras: recall@5 = 1,00; citações válidas = 1,00; concordância = 0,68.

## Catálogo

`catalog/ssdf-1.1/catalog.json`: 4 grupos, **19 práticas e 42 tarefas** (confirmado na publicação: a tabela tem 20 práticas e 47 tarefas, mas PW.3 e as tarefas PW.3.1, PW.3.2, PW.4.3, PW.4.5 e PW.5.2 foram movidas na v1.1).
`criteria.json`: 3 critérios verificáveis por tarefa, **rascunho** que precisa de revisão de especialista.
Para usar o texto e os exemplos oficiais da planilha, veja `catalog/source/README.md`.

## Estrutura

```
catalog/        catálogo e critérios (fonte da verdade, versionada)
samples/        evidências FICTÍCIAS (gerador em app/backend/tools/build_samples.py)
eval/           gold set e script de avaliação do RAG
docs/           requisitos, arquitetura, metodologia de maturidade, mapeamento
app/backend     FastAPI: ingestion/, rag/, llm/, analysis/, interview/, scoring/, reporting/, api/
app/frontend    React + Vite: Início, Documentos, Análise, Validação, Entrevista, Painel, Relatório
.githooks/      pre-commit que bloqueia .env, uploads e dados pessoais (git config core.hooksPath .githooks)
```

## Limitações (MVP)

- Busca só lexical (TF-IDF). Busca vetorial com pgvector fica para a fase 2.
- SQLite por padrão (Postgres opcional via `DATABASE_URL`). Sem login nem multiempresa.
- O modo mock é heurístico: serve para demonstrar o fluxo, não para avaliar de verdade.
- Critérios e faixas de maturidade são decisões do projeto, não do NIST.
- Fase 2: conectores GitHub/GitLab, login, multiempresa e módulo SP 800-218A.

## Aviso

Diagnóstico preparatório baseado em autoavaliação. Não substitui auditoria ou atestação independente e não garante aprovação.
O texto do SP 800-218 é publicação do governo dos EUA, de uso livre.
