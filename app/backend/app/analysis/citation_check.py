"""Confere se a citação da IA existe LITERALMENTE no texto (após normalizar espaços, caixa, acentos e aspas).

Reticências ("..." ou "…") separam partes: cada parte precisa existir, na ordem, no mesmo trecho.
O que não passar é descartado: a IA não pode inventar evidência.
"""
import re

from ..textutil import norm

MIN_LEN = 12


def _parts(quote: str) -> list[str]:
    return [p for p in (norm(x) for x in re.split(r"\.\.\.|…|\[\.\.\.\]", quote)) if p]


def contains(quote: str, text: str) -> bool:
    parts = _parts(quote)
    if not parts or sum(len(p) for p in parts) < MIN_LEN:
        return False
    t, pos = norm(text), 0
    for p in parts:
        i = t.find(p, pos)
        if i < 0:
            return False
        pos = i + len(p)
    return True


def verify(quote: str, chunk_id: int | None, chunks_by_id: dict) -> int | None:
    """Devolve o id do trecho onde a citação foi encontrada (primeiro o indicado pela IA, depois os demais), ou None."""
    if not quote:
        return None
    if chunk_id in chunks_by_id and contains(quote, chunks_by_id[chunk_id].text):
        return chunk_id
    for cid, ch in chunks_by_id.items():
        if contains(quote, ch.text):
            return cid
    return None


def context(quote: str, text: str, width: int = 220) -> dict:
    """Recorte do trecho ao redor da citação, para destacar na tela."""
    flat = " ".join(text.split())
    parts = _parts(quote)
    i = norm(flat).find(parts[0]) if parts else -1
    if i < 0:
        return {"before": "", "match": quote, "after": ""}
    j = i + len(parts[0])  # norm preserva o comprimento para texto já sem espaços duplicados, salvo acentos combinados
    return {"before": ("…" if i > width else "") + flat[max(0, i - width):i], "match": flat[i:j], "after": flat[j:j + width] + ("…" if j + width < len(flat) else "")}
