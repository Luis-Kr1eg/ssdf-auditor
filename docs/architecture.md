# Arquitetura

```
React (Vite) ──/api──▶ FastAPI ──▶ SQLite/Postgres
                         │
   ingestion/ extract → parsers (SBOM, SARIF, pipeline) → chunking
   rag/       TF-IDF (Index.search)                         ← fase 2: híbrida com pgvector
   llm/       base.py: evaluate · interview · interpret · narrative
              mock.py | ollama.py | openai_compat.py  (JSON schema)
   analysis/  evaluator → citation_check → evidence_type
   interview/ planner (lacunas) → session (declaração, teto 50%)
   scoring/   scoring.py (nota) · maturity.py (faixas)       ← sem IA
   reporting/ report.py (fortes, lacunas, narrativa, aviso)
```

## Modelo de dados

- `Assessment` (organização, escopo)
- `Document` (arquivo, parser, `evidence_class`: documento | artefato | registro, metadados)
- `Chunk` (trecho, página)
- `TaskResult` (uma por tarefa: sugestão da IA, `criteria` em JSON com citação, conferência, tipo de evidência,
  declaração e decisão do validador; `status` pending/validated; `na`)
- `InterviewTurn` (pergunta, critérios cobertos, artefato pedido, resposta, entrevistado)

## API principal

| Método | Rota | |
|---|---|---|
| POST | `/api/assessments` | cria avaliação |
| POST | `/api/assessments/{id}/documents` | upload (multipart, `evidence_class` opcional) |
| POST | `/api/assessments/{id}/samples` | carrega amostras fictícias |
| POST/GET | `/api/assessments/{id}/analysis` | inicia / acompanha a análise das 42 tarefas |
| POST | `/api/assessments/{id}/analysis/tasks/{tid}` | reanalisa uma tarefa |
| GET | `/api/assessments/{id}/tasks` | resultados por tarefa |
| PUT/DELETE | `/api/assessments/{id}/tasks/{tid}/validation` | valida / desfaz |
| POST | `/api/assessments/{id}/interview/next` | perguntas da próxima lacuna |
| POST | `/api/assessments/{id}/interview/{turn}/answer` | resposta → declaração |
| GET | `/api/assessments/{id}/score` · `/report` | painel e relatório |

Documentação interativa: `http://localhost:8000/docs`.

## Decisões

- **Sem IA no cálculo.** A IA devolve JSON validado por schema; `_clean()` normaliza respostas malformadas.
- **Citação literal.** Comparação após normalizar caixa, acentos, aspas e espaços; reticências separam partes que devem aparecer em ordem.
  A IA só pode citar os trechos que recebeu.
- **Fallback.** Erro da IA numa tarefa → mock naquela tarefa, registrado em `ai_provider`.
- **Reanálise** preserva as declarações da entrevista e volta a tarefa para pendente.
