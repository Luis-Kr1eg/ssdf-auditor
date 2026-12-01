# Metodologia de pontuação e maturidade

O NIST SP 800-218 **não define níveis de maturidade** nem pesos. Tudo abaixo é decisão metodológica deste projeto,
implementada em `app/backend/app/scoring/` e `app/backend/app/analysis/evidence_type.py`.

## 1. Hierarquia da evidência

| Tipo | Exemplos | Teto do critério | Justificativa |
|---|---|---|---|
| Documento | política, procedimento, padrão, ADR | 100% | mostra que a prática foi definida e aprovada |
| Artefato técnico | SBOM, YAML de pipeline, configuração exportada | 100% | prova a implementação técnica |
| Registro de execução **com data e resultado** | SARIF, relatório de teste, PR aprovado, ata | 100% | prova que a prática foi executada, e quando |
| Registro sem data ou sem resultado | log sem data, ata sem conclusão | 50% | não comprova execução no período |
| Declaração verbal (entrevista) | resposta sem artefato | 50% | estende a regra do auditor ISO para itens "de registro" |

A data e o resultado são detectados por expressão regular no trecho citado (ou nos metadados do SARIF/SBOM).
Sem citação conferida, o validador **não consegue** marcar documento, artefato ou registro: a API rebaixa para declaração.

## 2. Nota

- Critério: `min(STATUS, TETO)`, com STATUS = atende 1 · parcial 0,5 · não 0.
- Tarefa: média dos critérios × 100. **Só conta se validada** pelo profissional; pendente vale 0; "não se aplica" sai do cálculo.
- Prática, grupo e nota geral: média simples das tarefas aplicáveis (todas as 42 com o mesmo peso).
- A "projeção" do painel repete o cálculo aceitando a IA sem validação. Orienta, mas não é a nota.

## 3. Faixas

| Nota geral | Faixa | Leitura |
|---|---|---|
| < 20 | Inicial | práticas ad hoc ou não evidenciadas |
| 20–39 | Em estruturação | iniciativas isoladas, sem processo |
| 40–59 | Definida | processos definidos, pouca execução comprovada |
| 60–79 | Parcialmente pronta | maioria evidenciada, lacunas relevantes |
| ≥ 80 | Pronta para auditoria externa | **e** todos os grupos ≥ 60 **e** todas as tarefas validadas |

Se a nota passar de 80 sem as outras condições, a faixa fica em "Parcialmente pronta" com o motivo.

## 4. Fundamentação (para o trabalho acadêmico)

- **OWASP SAMM v2**: níveis 0–3 por prática; nossas faixas 2–4 equivalem aproximadamente a SAMM 1–3 no conjunto.
- **BSIMM**: observacional, usado como referência de que evidência de execução pesa mais que política declarada.
- **SP 800-218** seção 2: as tarefas são resultados esperados, não prescrições; por isso a avaliação é por critérios verificáveis.

Limiares escolhidos por julgamento (20/40/60/80 em degraus iguais). Recomenda-se calibrar com 2–3 avaliações reais e revisão de especialista.

## 5. Priorização das lacunas

Alta: nota < 40, ou grupo PS/RV < 60 (integridade e resposta a vulnerabilidades costumam ser exigidas por clientes).
Média: < 60. Baixa: 60–79. Tarefas pendentes são priorizadas pela projeção da IA e aparecem marcadas.
