"""Entrevista: a IA pergunta, uma pergunta por vez, tarefa por tarefa.

Para cada pergunta o entrevistado pode:
- responder por texto      -> vale como DECLARAÇÃO (teto de 50% na nota);
- anexar documentos        -> o arquivo entra nas evidências e a tarefa é reanalisada; citação conferida vale por inteiro;
- pular                    -> o critério fica sem evidência (conta como não atende até ser comprovado).
"""
import threading
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import catalog
from ..llm.base import get_llm
from ..llm.mock import MockLLM
from ..models import InterviewTurn, TaskResult
from . import planner


def _now():
    return datetime.now(timezone.utc)


def _asked(db: Session, aid: int):
    turns = db.scalars(select(InterviewTurn).where(InterviewTurn.assessment_id == aid).order_by(InterviewTurn.id)).all()
    return turns, {cid for t in turns for cid in t.criterion_ids}


_LOCK = threading.Lock()  # duas abas (ou dois cliques) não geram perguntas repetidas ao mesmo tempo


def _proven(results: list) -> set[str]:
    """Critérios já comprovados por citação conferida (ou de tarefa atendida / não aplicável): não precisam de pergunta."""
    out = set()
    for tr in results:
        for c in tr.criteria or []:
            if tr.na or (c.get("quote_verified") and c.get("ai_status") == "atende"):
                out.add(c["id"])
    return out


def _drop_stale(db: Session, turns: list, results: list) -> list:
    """Perguntas abertas que ficaram velhas: a análise dos documentos comprovou o critério depois que a pergunta foi gerada."""
    proven, keep = _proven(results), []
    for t in turns:
        if t.closed:
            keep.append(t)
            continue
        rest = [i for i in t.criterion_ids if i not in proven]
        if not rest:
            db.delete(t)
            continue
        if len(rest) < len(t.criterion_ids):
            t.criterion_ids = rest
        keep.append(t)
    db.commit()
    return keep


def cleanup(db: Session, aid: int) -> list[InterviewTurn]:
    """Remove perguntas abertas que os documentos já responderam e devolve o histórico atualizado."""
    with _LOCK:
        results = db.scalars(select(TaskResult).where(TaskResult.assessment_id == aid)).all()
        return _drop_stale(db, _asked(db, aid)[0], results)


def next_questions(db: Session, aid: int, task_id: str | None = None) -> list[InterviewTurn]:
    with _LOCK:
        return _next_questions(db, aid, task_id)


def _next_questions(db: Session, aid: int, task_id: str | None = None) -> list[InterviewTurn]:
    """Devolve perguntas abertas; se não houver, gera as da próxima lacuna (ou da tarefa pedida)."""
    results = db.scalars(select(TaskResult).where(TaskResult.assessment_id == aid)).all()
    turns = _drop_stale(db, _asked(db, aid)[0], results)
    asked = {cid for t in turns for cid in t.criterion_ids}
    pending = [t for t in turns if not t.closed and (task_id is None or t.task_id == task_id)]
    if pending:
        return pending
    g = planner.gaps(results, asked)
    if task_id:
        g = [x for x in g if x[0]["id"] == task_id]
    if not g:
        return []
    task, open_c = g[0]
    llm = get_llm()
    try:
        raw = llm.interview(task, open_c, [t.question for t in turns if t.task_id == task["id"]])
    except Exception:
        raw = MockLLM().interview(task, open_c, [])
    valid = {c["id"] for c in open_c}
    new, covered = [], set()
    for q in (raw.get("questions") or [])[:4]:
        # cada critério entra em uma pergunta só (a IA às vezes repete o mesmo critério em várias perguntas)
        ids = [i for i in dict.fromkeys(q.get("criterion_ids", [])) if i in valid and i not in covered]
        if not ids or not str(q.get("question", "")).strip():
            continue
        covered |= set(ids)
        t = InterviewTurn(assessment_id=aid, task_id=task["id"], criterion_ids=ids, question=str(q.get("question", ""))[:1000],
                          artifact_requested=str(q.get("artifact", ""))[:500])
        db.add(t)
        new.append(t)
    rest = [c for c in open_c if c["id"] not in covered]
    if rest:  # a IA esqueceu algum critério (ou não devolveu nada): completa com o modelo determinístico
        for q in MockLLM().interview(task, rest, [])["questions"]:
            t = InterviewTurn(assessment_id=aid, task_id=task["id"], criterion_ids=q["criterion_ids"], question=q["question"], artifact_requested=q["artifact"])
            db.add(t)
            new.append(t)
    db.commit()
    return new


def _task_result(db: Session, aid: int, task_id: str) -> TaskResult:
    tr = db.scalar(select(TaskResult).where(TaskResult.assessment_id == aid, TaskResult.task_id == task_id))
    if tr is None:
        task = catalog.task(task_id)
        tr = TaskResult(assessment_id=aid, task_id=task_id, ai_status="ausente", ai_provider="entrevista", criteria=[
            {"id": c["id"], "text": c["text"], "expected": c["evidence"], "ai_status": "nao", "quote": "", "quote_verified": False,
             "evidence_class": "nenhuma", "status": "nao", "evidence": "nenhuma"} for c in task["criteria"]])
        db.add(tr)
        db.flush()
    return tr


def _refresh_status(tr: TaskResult):
    sts = {c["ai_status"] for c in tr.criteria}
    tr.ai_status = "atendida" if sts == {"atende"} else "ausente" if sts == {"nao"} else "parcial"
    if tr.status == "validated":
        tr.status = "pending"  # nova informação: precisa de nova validação


def _say(turn: InterviewTurn, role: str, text: str, **extra):
    turn.chat = list(turn.chat or []) + [{"role": role, "text": text[:3000], "at": _now().isoformat(), **extra}]


def answer(db: Session, turn: InterviewTurn, text: str, respondent: str = "", force: bool = False) -> dict:
    """Mensagem do entrevistado. Cumprimento ou dúvida: a assistente responde e a pergunta continua aberta.
    Resposta de verdade: vira declaração. `force` registra como resposta sem classificar (usado junto com anexo)."""
    task = catalog.task(turn.task_id)
    crit = [c for c in task["criteria"] if c["id"] in turn.criterion_ids]
    history = [m for m in (turn.chat or [])]
    try:
        raw = get_llm().interpret(task, crit, turn.question, text, history, turn.artifact_requested)
    except Exception:
        raw = MockLLM().interpret(task, crit, turn.question, text, history, turn.artifact_requested)
    intent = raw.get("intent") if raw.get("intent") in ("resposta", "duvida", "conversa") else "resposta"
    if force:
        intent = "resposta"
    reply = str(raw.get("reply") or "").strip() or "Obrigado, anotei!"
    _say(turn, "user", text, intent=intent)
    if intent != "resposta":  # nada é registrado: a pergunta continua esperando a resposta
        _say(turn, "assistant", reply, intent=intent)
        if respondent:
            turn.respondent = respondent
        db.commit()
        return {"intent": intent, "reply": reply, "suggested": {}, "comment": raw.get("comment", "")}
    if not force:
        _say(turn, "assistant", reply, intent=intent)
    sug = {c.get("id"): c.get("status") for c in raw.get("criteria", []) if isinstance(c, dict)}
    turn.answer, turn.respondent, turn.answered_at, turn.skipped = text, respondent, _now(), False

    tr = _task_result(db, turn.assessment_id, turn.task_id)
    new = []
    for c in tr.criteria:
        c = dict(c)
        if c["id"] in turn.criterion_ids:
            st = sug.get(c["id"]) if sug.get(c["id"]) in ("atende", "parcial", "nao") else "parcial"
            c["declaration"] = {"turn_id": turn.id, "status": st, "answer": text[:1500], "respondent": respondent}
            if not c.get("quote_verified"):  # sem documento: vale como declaração verbal, com teto
                c.update(ai_status=st, evidence_class="declaracao", status=st, evidence="declaracao")
        new.append(c)
    tr.criteria = new  # reatribui para o SQLAlchemy detectar a mudança no JSON
    _refresh_status(tr)
    db.commit()
    return {"intent": "resposta", "reply": reply, "suggested": sug, "comment": raw.get("comment", "")}


def skip(db: Session, turn: InterviewTurn, respondent: str = "") -> None:
    turn.skipped, turn.answer, turn.respondent, turn.answered_at = True, None, respondent, _now()
    _say(turn, "user", "Pular esta pergunta")
    _say(turn, "assistant", "Sem problemas, vamos para a próxima! Esse ponto fica sem evidência por enquanto e você pode voltar a ele depois.")
    _task_result(db, turn.assessment_id, turn.task_id)  # a tarefa passa a constar como avaliada (sem evidência)
    db.commit()


def skip_task(db: Session, aid: int, task_id: str, respondent: str = "") -> int:
    """Pula a tarefa inteira: as perguntas abertas e os critérios que ainda não foram perguntados."""
    turns, asked = _asked(db, aid)
    n = 0
    for t in turns:
        if t.task_id == task_id and not t.closed:
            t.skipped, t.respondent, t.answered_at = True, respondent, _now()
            if n == 0:
                _say(t, "user", "Pular esta tarefa")
                _say(t, "assistant", "Combinado, pulei esta tarefa inteira. Ela fica sem evidência no laudo por enquanto. Vamos para a próxima! 👉")
            n += 1
    task = catalog.task(task_id)
    rest = [c["id"] for c in task["criteria"] if c["id"] not in asked]
    if rest:
        db.add(InterviewTurn(assessment_id=aid, task_id=task_id, criterion_ids=rest, question="(tarefa pulada pelo entrevistado)",
                             skipped=True, respondent=respondent, answered_at=_now()))
        n += 1
    _task_result(db, aid, task_id)
    db.commit()
    return n


def evidence_reply(db: Session, turn: InterviewTurn, tr: TaskResult, filenames: list[str]) -> str:
    """Resposta da assistente depois de reanalisar a tarefa com o anexo (sem nova chamada à IA)."""
    names = ", ".join(filenames)
    mine = [c for c in tr.criteria if c["id"] in turn.criterion_ids]
    ok = [c for c in mine if c.get("quote_verified") and c.get("doc_name") in filenames]
    other = [c for c in mine if c.get("quote_verified") and c.get("doc_name") not in filenames]
    miss = [c for c in mine if not c.get("quote_verified")]
    if ok and not miss:
        msg = f"Recebi {names} e conferi: o documento comprova o que eu perguntei ✅"
        q = ok[0].get("quote", "")
        if q:
            msg += f' — por exemplo, o trecho "{q[:160]}{"…" if len(q) > 160 else ""}".'
        msg += " Isso vale a nota cheia, depois da validação do auditor."
    elif ok:
        msg = (f"Recebi {names}. Ele comprova parte do que perguntei ({', '.join(c['id'] for c in ok)}), "
               f"mas não encontrei nada sobre: {'; '.join(c['text'].rstrip('.').lower() for c in miss)}. "
               "Se tiver outro documento sobre isso, pode anexar também.")
    else:
        msg = (f"Recebi {names}, mas não encontrei nele um trecho que comprove o que perguntei. "
               + ("O que você escreveu fica valendo como declaração (até metade da nota). " if turn.answer and not turn.answer.startswith("(evid") else "")
               + "Se tiver outro arquivo (ex.: " + (turn.artifact_requested or "o registro com data e resultado") + "), é só anexar.")
    if other and not ok:
        msg += f" Obs.: {', '.join(c['id'] for c in other)} já estava comprovado por outro documento."
    _say(turn, "assistant", msg, intent="evidencia")
    db.commit()
    return msg


def attached(db: Session, turn: InterviewTurn, filenames: list[str], text: str, respondent: str = "") -> dict:
    """Registra que a resposta veio com arquivos. A reanálise da tarefa é feita por quem chama (evaluator)."""
    if not text:
        _say(turn, "user", f"📎 {', '.join(filenames)}")
    else:
        turn.chat = [dict(m, text=m["text"] + f"\n📎 {', '.join(filenames)}") if i == len(turn.chat or []) - 1 and m["role"] == "user" else m
                     for i, m in enumerate(turn.chat or [])]
    turn.attachments = list(turn.attachments or []) + filenames
    if turn.answer is None:
        turn.answer = text or f"(evidência anexada: {', '.join(filenames)})"
    turn.respondent, turn.answered_at, turn.skipped = respondent or turn.respondent, _now(), False
    db.commit()
    return {"attachments": turn.attachments}
