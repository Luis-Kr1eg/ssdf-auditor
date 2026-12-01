import { Fragment, useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { api } from "../api";
import type { Assessment } from "../types";

const EV: Record<string, string> = { documento: "documento", artefato: "artefato técnico", registro: "registro", registro_incompleto: "registro incompleto", declaracao: "declaração verbal", nenhuma: "sem evidência" };
const ST: Record<string, string> = { atende: "atende", parcial: "atende parcialmente", nao: "não atende" };

type Msg = { role: "user" | "assistant"; text: string; at?: string; intent?: string };

/** Mensagens de uma pergunta. Perguntas antigas (antes do chat) não têm `chat`: monta a partir da resposta. */
function messages(t: any): Msg[] {
  if (t.chat?.length) return t.chat;
  if (t.skipped) return [{ role: "user", text: "Pular" }];
  if (t.answer) return [{ role: "user", text: t.answer + (t.attachments?.length ? `\n📎 ${t.attachments.join(", ")}` : ""), at: t.answered_at }];
  return [];
}

function Registered({ t }: { t: any }) {
  if (!t.result?.length) return null;
  return (
    <details className="registered">
      <summary>o que ficou registrado</summary>
      <ul className="small result">
        {t.result.map((r: any) => (
          <li key={r.id}>
            <code>{r.id}</code> <span className={"tag " + r.ai_status}>{ST[r.ai_status] || r.ai_status}</span>{" "}
            {r.quote_verified ? <>pelo documento <b>{r.doc_name}</b></> : <>{EV[r.evidence_class] || r.evidence_class}{r.evidence_class === "declaracao" && " (até 50% da nota)"}</>}
            {r.quote_verified && r.declared && r.declared !== r.ai_status && (
              <div className="warn">A resposta indicou "{ST[r.declared]}", mas o documento comprova. Prevalece o documento; confira na validação.</div>
            )}
          </li>
        ))}
      </ul>
    </details>
  );
}

export default function Entrevista({ a, goTask }: { a: Assessment; goTask: (id: string) => void }) {
  const [hist, setHist] = useState<any>({ turns: [], remaining: [], progress: { total: 42, done: 0 } });
  const [focus, setFocus] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [respondent, setRespondent] = useState(localStorage.getItem("respondent") || "");
  const [busy, setBusy] = useState("");
  const [pending, setPending] = useState<Msg | null>(null); // mensagem enviada, esperando a assistente
  const [err, setErr] = useState("");
  const fileInput = useRef<HTMLInputElement>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const base = `/api/assessments/${a.id}/interview`;

  const load = () => api.get<any>(base).then(setHist).catch(e => setErr(e.message));
  useEffect(() => { load(); }, [a.id]);
  useEffect(() => { localStorage.setItem("respondent", respondent); }, [respondent]);

  const open = hist.turns.filter((t: any) => !t.answer && !t.skipped);
  const current = (focus && open.find((t: any) => t.task_id === focus)) || open[0];
  const finished = !open.length && !hist.remaining.length;
  const shown = hist.turns.filter((t: any) => t.answer || t.skipped || t.id === current?.id)
    .filter((t: any) => !(t.skipped && !t.chat?.length)); // ao pular a tarefa, só a pergunta em que se clicou aparece

  const ask = async (taskId?: string) => {
    setBusy("Preparando as próximas perguntas…"); setErr("");
    try {
      const qs = await api.post<any[]>(`${base}/next${taskId ? `?task_id=${taskId}` : ""}`);
      if (taskId) setFocus(taskId); else if (qs[0]) setFocus(qs[0].task_id);
      await load();
    } catch (e: any) { setErr(e.message); }
    setBusy("");
  };
  useEffect(() => { if (!busy && !current && hist.remaining.length) ask(); }, [hist]);
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [hist, pending, busy]);

  const reset = () => { setText(""); setFiles([]); if (fileInput.current) fileInput.current.value = ""; };
  const act = async (label: string, mine: Msg | null, fn: () => Promise<any>) => {
    setBusy(label); setErr(""); setPending(mine); reset();
    try { await fn(); await load(); }
    catch (e: any) { setErr(e.message); if (mine) setText(mine.text); }
    setPending(null); setBusy("");
  };
  const send = () => {
    if (!current || busy || (!text.trim() && !files.length)) return;
    const msg = text.trim();
    const shownMsg: Msg = { role: "user", text: msg + (files.length ? `${msg ? "\n" : ""}📎 ${files.map(f => f.name).join(", ")}` : "") };
    const fs = files;
    return act(fs.length ? "Lendo o arquivo e conferindo…" : "digitando…", shownMsg, () => {
      if (fs.length) {
        const fd = new FormData();
        fs.forEach(f => fd.append("files", f));
        fd.append("answer", msg); fd.append("respondent", respondent);
        return api.post(`${base}/${current.id}/evidence`, fd);
      }
      return api.post(`${base}/${current.id}/answer`, { answer: msg, respondent });
    });
  };
  const skip = (whole: boolean) => current && act("digitando…", { role: "user", text: whole ? "Pular esta tarefa" : "Pular esta pergunta" },
    () => api.post(`${base}/${current.id}/skip`, { respondent, whole_task: whole }));
  const onKey = (e: KeyboardEvent) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } };

  const pct = Math.round((100 * hist.progress.done) / Math.max(hist.progress.total, 1));
  const name = respondent.split(/[ ,(]/)[0];
  let lastTask = "";

  return (
    <div className="split">
      <aside className="card side">
        <h3>Progresso</h3>
        <div className="progress"><div style={{ width: `${pct}%` }} /><span>{hist.progress.done}/{hist.progress.total} tarefas</span></div>
        <label>Quem está respondendo<input placeholder="Nome e papel (ex.: Ana, dev lead)" value={respondent} onChange={e => setRespondent(e.target.value)} /></label>
        <h3 style={{ marginTop: 14 }}>Próximas tarefas</h3>
        <p className="muted small">Na ordem do framework. O que os documentos já comprovaram fica de fora.</p>
        <ul className="list compact">
          {hist.remaining.map((r: any) => (
            <li key={r.id} className={current?.task_id === r.id ? "sel" : ""}>
              <span><code>{r.id}</code> {r.name}</span>
              <button className="link" disabled={!!busy} onClick={() => ask(r.id)}>ir</button>
            </li>
          ))}
          {!hist.remaining.length && <li className="muted">Nenhuma tarefa pendente.</li>}
        </ul>
      </aside>

      <section className="card chatcard">
        <div className="chatlog">
          <div className="msg assistant">
            <div className="avatar">🤖</div>
            <div className="bubble">
              Olá{name ? `, ${name}` : ""}! 👋 Eu sou a assistente da autoavaliação de desenvolvimento seguro (NIST SSDF).
              Vou fazer algumas perguntas sobre como a sua equipe trabalha, uma de cada vez.
              {"\n\n"}Pode responder do seu jeito, me perguntar se não entender algo, <b>anexar um documento</b> que comprove (📎) ou <b>pular</b>. Vamos lá?
            </div>
          </div>

          {shown.map((t: any) => {
            const header = t.task_id !== lastTask;
            lastTask = t.task_id;
            const isCurrent = t.id === current?.id;
            return (
              <Fragment key={t.id}>
                {header && (
                  <div className="taskdiv">
                    <span className="muted small">{t.practice} · {t.practice_name}</span>
                    <b><code>{t.task_id}</code> {t.task_name}</b>
                  </div>
                )}
                <div className="msg assistant">
                  <div className="avatar">🤖</div>
                  <div className="bubble">
                    {t.question}
                    {t.artifact_requested && <div className="hint">📎 Se tiver, um documento que comprovaria: {t.artifact_requested}</div>}
                  </div>
                </div>
                {messages(t).map((m, i) => (
                  <div key={i} className={"msg " + m.role}>
                    {m.role === "assistant" && <div className="avatar">🤖</div>}
                    <div className="bubble">{m.text}</div>
                  </div>
                ))}
                {isCurrent && pending && <div className="msg user"><div className="bubble">{pending.text}</div></div>}
                {!isCurrent && !t.skipped && (
                  <div className="meta">
                    <Registered t={t} />
                    <button className="link small" onClick={() => goTask(t.task_id)}>validar {t.task_id} →</button>
                  </div>
                )}
              </Fragment>
            );
          })}

          {busy && (
            <div className="msg assistant">
              <div className="avatar">🤖</div>
              <div className="bubble typing">{busy === "digitando…" ? <span className="dots"><i /><i /><i /></span> : busy}</div>
            </div>
          )}
          {finished && (
            <div className="msg assistant">
              <div className="avatar">🤖</div>
              <div className="bubble">Terminamos! 🎉 Obrigado pela paciência. Agora o auditor confere as respostas na aba <b>Validação</b> e o laudo sai na aba <b>Relatório / laudo</b>.</div>
            </div>
          )}
          {err && <p className="error">Ops, algo deu errado: {err}</p>}
          <div ref={bottom} />
        </div>

        {current && (
          <div className="composer">
            {files.length > 0 && (
              <div className="chips">{files.map(f => <span key={f.name} className="chip">📎 {f.name}</span>)}
                <button className="link small" onClick={() => { setFiles([]); if (fileInput.current) fileInput.current.value = ""; }}>remover</button></div>
            )}
            <div className="composer-row">
              <button className="icon" title="Anexar documento" disabled={!!busy} onClick={() => fileInput.current?.click()}>📎</button>
              <input ref={fileInput} type="file" multiple hidden onChange={e => setFiles(Array.from(e.target.files || []))} />
              <textarea rows={1} value={text} onChange={e => setText(e.target.value)} onKeyDown={onKey} disabled={!!busy}
                placeholder="Escreva sua resposta… (Enter envia, Shift+Enter quebra linha)" />
              <button className="primary send" disabled={!!busy || (!text.trim() && !files.length)} onClick={send}>Enviar</button>
            </div>
            <div className="row small">
              <button className="link" disabled={!!busy} onClick={() => skip(false)}>Pular pergunta</button>
              <button className="link" disabled={!!busy} onClick={() => skip(true)}>Pular tarefa {current.task_id}</button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
