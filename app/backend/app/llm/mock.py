"""Modo sem IA: heurísticas determinísticas por sobreposição de termos.

Serve para rodar o produto desde o dia 1 e para os testes. As citações são frases reais dos trechos,
então passam na conferência literal. A confiança é sempre baixa para deixar claro que não é uma IA.
"""
import re

from ..textutil import sentences, tokens
from .base import LLM

ARTIFACT_BY_EVIDENCE = {
    "documento": "a política, o procedimento ou o padrão aprovado (com versão e data)",
    "artefato": "o artefato técnico (ex.: YAML do pipeline, SBOM, configuração exportada)",
    "registro": "um registro de execução recente com data e resultado (ex.: relatório, log, ata, pull request)",
}
GREETING = re.compile(r"^\s*(oi+|ol[aá]|opa|e a[ií]|bom dia|boa tarde|boa noite|tudo bem|teste|hello|hi)\b", re.I)
DOUBT = re.compile(r"(\?\s*$|^\s*(o que [eé]|como assim|n[aã]o entendi|explica|pode explicar|me d[aá] um exemplo|exemplo|qual a diferen))", re.I)
NEG = re.compile(r"^\s*(n[aã]o|ainda n[aã]o|nunca|nenhum|inexistente|n[aã]o sei|n[aã]o temos|n[aã]o h[aá])\b", re.I)


class MockLLM(LLM):
    name = "mock"

    @staticmethod
    def _best(crit_text: str, keywords: str, hits):
        core = set(tokens(crit_text))
        kw = set(tokens(keywords)) - core
        best = (0.0, "", 0)
        for h in hits:
            for s in sentences(h.text):
                st = set(tokens(s))
                if not st or not core:
                    continue
                score = len(st & core) / len(core) + (0.1 if len(st & kw) >= 2 else 0)
                if score > best[0]:
                    best = (score, s, h.chunk_id)
        return best

    def evaluate(self, task, hits):
        out = []
        for c in task["criteria"]:
            score, quote, cid = self._best(c["text"], task.get("keywords", ""), hits)
            st = "atende" if score >= 0.5 else "parcial" if score >= 0.3 else "nao"
            out.append({"id": c["id"], "status": st, "quote": quote if st != "nao" else "", "chunk_id": cid if st != "nao" else 0})
        sts = {c["status"] for c in out}
        status = "atendida" if sts == {"atende"} else "ausente" if sts == {"nao"} else "parcial"
        n_ok = sum(c["status"] != "nao" for c in out)
        return {"status": status, "confidence": 0.3, "criteria": out,
                "summary": f"Modo sem IA: {n_ok} de {len(out)} critérios têm trecho com termos relacionados. Confira a citação antes de validar."}

    def interview(self, task, gaps, asked):
        qs = []
        for c in gaps[:3]:
            q = (f"Sobre \"{task['name_pt']}\" ({task['id']}): {c['text'].rstrip('.')}? "
                 f"Como isso é feito hoje, com que frequência, quem é o responsável e onde fica o registro?")
            if q not in asked:
                qs.append({"question": q, "criterion_ids": [c["id"]], "artifact": ARTIFACT_BY_EVIDENCE.get(c["evidence"], "um documento que comprove")})
        return {"questions": qs}

    def interpret(self, task, criteria, question, answer, history=None, artifact=""):
        a = answer.strip()
        if GREETING.search(a) and len(a) < 40:
            return {"intent": "conversa", "criteria": [], "comment": "Cumprimento: nada registrado.",
                    "reply": f"Olá! 😊 Vamos lá: {question}"}
        if DOUBT.search(a) and (not NEG.search(a) or re.search(r"n[aã]o entendi|n[aã]o sei o que", a, re.I)):
            ex = artifact or ARTIFACT_BY_EVIDENCE.get(criteria[0]["evidence"] if criteria else "documento", "um documento")
            return {"intent": "duvida", "criteria": [], "comment": "Dúvida do entrevistado: nada registrado.",
                    "reply": (f"Claro, eu explico! A ideia é entender se a empresa faz isto: {criteria[0]['text'].rstrip('.').lower() if criteria else task['name_pt'].lower()}. "
                              f"Uma boa resposta conta como é feito hoje, com que frequência, quem é o responsável e onde fica o registro. "
                              f"O que comprovaria seria, por exemplo, {ex}. Pode me contar como funciona aí?")}
        if not a or NEG.search(a):
            st = "nao"
        else:
            detail = sum(bool(re.search(p, a, re.I)) for p in (r"\d", r"respons|equipe|time|gerente|lead", r"mensal|semanal|di[aá]ri|trimestral|anual|cada|todo|sempre", r"jira|confluence|github|gitlab|wiki|drive|sharepoint|reposit|pasta|ferramenta"))
            st = "atende" if detail >= 2 and len(a) > 60 else "parcial"
        if st == "nao":
            reply = "Sem problemas, obrigado pela sinceridade! Isso é bem comum e vai virar um item do plano de ação no laudo."
        elif st == "parcial":
            reply = ("Obrigado, anotei! Para deixar a resposta mais completa, ajudaria dizer com que frequência isso acontece, "
                     "quem é o responsável e onde fica o registro.")
        else:
            reply = "Perfeito, obrigado pelos detalhes! Anotei."
        if st != "nao":
            reply += " Lembrando: sem documento isso vale como declaração (até metade da nota); se anexar o comprovante, vale a nota cheia."
        return {"intent": "resposta", "criteria": [{"id": c["id"], "status": st} for c in criteria], "reply": reply,
                "comment": "Modo sem IA: sugestão por heurística (detalhes de frequência, responsável e local do registro)."}

    def narrative(self, facts):
        s = (f"A autoavaliação SSDF de {facts['org']} chegou a {facts['overall']}% de atendimento validado, "
             f"na faixa \"{facts['band']}\". {facts['validated']} de {facts['total']} tarefas foram validadas pelo profissional. ")
        weak = sorted(facts["groups"], key=lambda g: g["score"])
        if weak:
            s += f"O grupo mais fraco é {weak[0]['id']} ({weak[0]['score']}%) e o mais forte é {weak[-1]['id']} ({weak[-1]['score']}%)."
        return {"summary": s,
                "strengths": [f"{x['id']} ({x['name']}): {x['score']}%" for x in facts["strengths"][:5]],
                "improvements": [f"{x['id']} ({x['name']}): comprovar que {x['missing'][0][0].lower() + x['missing'][0][1:] if x['missing'] else 'a prática é executada'}" for x in facts["gaps"][:7]]}
