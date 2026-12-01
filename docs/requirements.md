# Requisitos (MVP)

## Funcionais
- RF01 Criar avaliação (organização, escopo).
- RF02 Anexar PDF, DOCX, XLSX, TXT/MD/LOG, SBOM CycloneDX/SPDX (JSON), SARIF, YAML de pipeline; sugerir o tipo de evidência e permitir correção.
- RF03 Analisar as 42 tarefas do SSDF 1.1 por critério, com citação literal conferida.
- RF04 Descartar citações inexistentes e informar a quantidade descartada.
- RF05 Entrevistar sobre lacunas, pedindo o artefato comprobatório; registrar a resposta como declaração.
- RF06 Validação humana por critério (status e tipo de evidência), com "não se aplica", observação e nome de quem valida.
- RF07 Nota por código, com pesos de evidência e faixas de maturidade.
- RF08 Painel: radar por grupo, barras por prática, mapa das tarefas.
- RF09 Relatório imprimível: resumo, pontos fortes, lacunas priorizadas, metodologia e aviso legal.

## Não funcionais
- RNF01 Funciona sem IA (mock) e com IA local (Ollama) ou compatível com OpenAI, trocando só o `.env`.
- RNF02 Nenhuma chave no código; pre-commit bloqueia `.env`, uploads e dados pessoais.
- RNF03 Sobe com um comando (`docker compose up`).
- RNF04 Testes automatizados do cálculo, da conferência de citação e dos parsers.
