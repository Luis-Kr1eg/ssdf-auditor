"""Normalização de texto e tokenização bilíngue (pt/en) para busca e conferência de citações."""
import re
import unicodedata

STOP = set("""a o e é de da do das dos em no na nos nas um uma uns umas para por com sem que se ao aos à às ou como mais
menos ser são foi há pelo pela pelos pelas sua seu suas seus este esta estes estas esse essa isso cada todo toda todos
todas the of and to in for on with by an be is are or as at from that this it its all any each should must can into
not no ex etc""".split())


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm(s: str) -> str:
    """Forma canônica para comparar citações: minúsculas, sem acento, aspas e travessões unificados, espaços colapsados."""
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'").replace("–", "-").replace("—", "-")
    s = strip_accents(s.lower())
    return " ".join(s.split())


def stem(t: str) -> str:
    for suf in ("coes", "cao", "mente", "ing", "es", "s"):
        if len(t) > len(suf) + 3 and t.endswith(suf):
            return t[: -len(suf)]
    return t


def tokens(s: str) -> list[str]:
    return [stem(t) for t in re.findall(r"[a-z0-9][a-z0-9\-_.]*[a-z0-9]|[a-z0-9]", strip_accents(s.lower())) if t not in STOP and len(t) > 1]


def sentences(s: str) -> list[str]:
    parts = re.split(r"(?<=[.!?;])\s+|\n+", s)
    return [p.strip() for p in parts if len(p.strip()) > 15]
