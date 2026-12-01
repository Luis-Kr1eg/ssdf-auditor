import re
import time

import httpx

from .. import config


class QuotaExceeded(Exception):
    """Cota do provedor esgotada por um período longo (ex.: limite diário do plano gratuito). Não adianta esperar."""


def _retry_delay(r: httpx.Response) -> float | None:
    """Segundos que o provedor pede para esperar (cabeçalho Retry-After ou campo retryDelay do Google)."""
    try:
        return float(r.headers.get("retry-after", ""))
    except ValueError:
        pass
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', r.text or "")
    return float(m.group(1)) if m else None


def _is_long_quota(r: httpx.Response, delay: float | None) -> bool:
    return bool(re.search(r"PerDay|per day|daily", r.text or "", re.I)) or (delay is not None and delay > 90)


def post_json(url: str, payload: dict, headers: dict | None = None, retries: int | None = None) -> dict:
    last = None
    retries = config.LLM_RETRIES if retries is None else retries
    for attempt in range(retries + 1):
        try:
            r = httpx.post(url, json=payload, headers=headers or {}, timeout=config.LLM_TIMEOUT)
            if r.status_code == 429:
                delay = _retry_delay(r)
                if _is_long_quota(r, delay):  # limite diário: falha na hora em vez de esperar minutos à toa
                    raise QuotaExceeded(f"cota esgotada ({payload.get('model', '')})")
            if r.status_code in (429, 500, 502, 503, 504):
                raise httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
            r.raise_for_status()
            return r.json()
        except (httpx.TimeoutException, httpx.TransportError, httpx.HTTPStatusError) as e:
            last = e
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 429:
                raise
            if attempt == retries:
                break
            wait = min(2 ** attempt, 10)
            # 429 = limite por minuto: respeita o tempo pedido pelo provedor (até 60 s)
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code == 429:
                delay = _retry_delay(e.response)
                wait = min(max(delay if delay is not None else 5 * 2 ** attempt, 1), 60)
            time.sleep(wait)
    raise last
