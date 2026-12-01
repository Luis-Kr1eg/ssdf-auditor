"""Busca lexical TF-IDF sobre os trechos de uma avaliação.

Fase 1 do MVP. A busca híbrida (palavras + vetor com pgvector) entra na fase 2, atrás desta mesma interface `Index.search`.
"""
import math
from collections import Counter
from dataclasses import dataclass

from ..textutil import tokens

# reforço por tipo de documento quando a tarefa espera aquele tipo de evidência
CLASS_BOOST = 1.3


@dataclass
class Hit:
    chunk_id: int
    doc_id: int
    doc_name: str
    evidence_class: str
    page: int | None
    text: str
    score: float


class Index:
    def __init__(self, chunks):
        """chunks: objetos com id, text, page e document (id, filename, evidence_class)."""
        self.chunks = list(chunks)
        self.tf = [Counter(tokens(c.text)) for c in self.chunks]
        self.len = [max(sum(tf.values()), 1) for tf in self.tf]
        df = Counter()
        for tf in self.tf:
            df.update(tf.keys())
        n = max(len(self.chunks), 1)
        self.idf = {t: math.log((1 + n) / (1 + d)) + 1 for t, d in df.items()}
        self.avg = sum(self.len) / n if self.chunks else 1

    def search(self, query: str, k: int = 5, prefer: list[str] | None = None, min_terms: int = 2) -> list[Hit]:
        q = Counter(tokens(query))
        if not q or not self.chunks:
            return []
        prefer = set(prefer or [])
        scored = []
        for c, tf, ln in zip(self.chunks, self.tf, self.len):
            common = [t for t in q if t in tf]
            if len(common) < min_terms:
                continue
            norm = 0.5 + 0.5 * ln / self.avg  # penaliza trechos longos, como no BM25
            s = sum(self.idf[t] * (1 + math.log(tf[t])) / norm for t in common) / math.sqrt(sum(q.values()))
            if c.document.evidence_class in prefer:
                s *= CLASS_BOOST
            scored.append(Hit(c.id, c.document.id, c.document.filename, c.document.evidence_class, c.page, c.text, round(s, 4)))
        scored.sort(key=lambda h: h.score, reverse=True)
        out, seen = [], set()
        for h in scored:
            key = " ".join(h.text.split())[:300]
            if key in seen:
                continue
            seen.add(key)
            out.append(h)
            if len(out) == k:
                break
        return out


def task_query(task: dict) -> str:
    """Pergunta de busca: texto oficial + nome em português + critérios + palavras-chave (bilíngue)."""
    crit = " ".join(c["text"] for c in task.get("criteria", []))
    return f"{task['text']} {task['name_pt']} {crit} {task.get('keywords', '')} {task.get('keywords', '')}"
