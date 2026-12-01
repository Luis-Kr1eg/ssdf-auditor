"""Divide o texto em trechos por parágrafo, até ~CHUNK_CHARS caracteres, com sobreposição de uma frase."""
import re

from .. import config


def chunk(pages, size: int | None = None):
    size = size or config.CHUNK_CHARS
    out = []
    for page, text in pages:
        paras = [p.strip() for p in re.split(r"\n\s*\n|\n(?=[A-Z0-9#•\-*])", text or "") if p.strip()]
        buf = ""
        for p in paras:
            while len(p) > size:  # parágrafo gigante: corta em limites de frase
                cut = p.rfind(". ", 0, size)
                cut = cut + 1 if cut > size // 3 else size
                if buf:
                    out.append((page, buf))
                    buf = ""
                out.append((page, p[:cut].strip()))
                p = p[cut:].strip()
            if len(buf) + len(p) + 1 > size and buf:
                out.append((page, buf))
                last = re.split(r"(?<=[.!?])\s+", buf)[-1]
                buf = (last + "\n" if len(last) < size // 4 else "") + p
            else:
                buf = f"{buf}\n{p}" if buf else p
        if buf:
            out.append((page, buf))
    return out
