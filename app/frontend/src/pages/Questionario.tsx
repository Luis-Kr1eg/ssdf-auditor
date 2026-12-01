import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import type { Assessment, CritStatus, Evidence, TaskRow } from "../types";
import { EVIDENCE_LABEL, STATUS_LABEL } from "../types";

const getReviewer = () => { try { return localStorage.getItem("reviewer") || ""; } catch { return ""; } };
const setReviewerLS = (v: string) => { try { localStorage.setItem("reviewer", v); } catch { /* sem storage */ } };

export default function Questionario({ a, focus }: { a: Assessment; focus: string | null }) {
  const [rows, setRows] = useState<TaskRow[]>([]);
  const [sel, setSel] = useState<string | null>(focus);
  const [filter, setFilter] = useState("todas");
  const [draft, setDraft] = useState<Record<string, { status: CritStatus; evidence: Evidence }>>({});
  const [na, setNa] = useState(false);
  const [note, setNote] = useState("");
  const [reviewer, setReviewer] = useState(getReviewer());
  const [msg, setMsg] = useState("");
  const base = `/api/assessments/${a.id}`;

  const load = () => api.get<TaskRow[]>(`${base}/tasks`).then(r => { setRows(r); if (!sel && r.length) setSel(r[0].task.id); });
  useEffect(() => { load(); }, [a.id]);
  const row = rows.find(r => r.task.id === sel);

  useEffect(() => {
    if (!row) return;
    const d: Record<string, any> = {};
    const crit = row.criteria.length ? row.criteria : row.task.criteria.map(c => ({ id: c.id, status: "nao", evidence: "nenhuma" } as any));
    crit.forEach(c => { d[c.id] = { status: c.status, evidence: c.evidence }; });
    setDraft(d); setNa(!!row.na); setNote(row.note || "");
  }, [row?.task.id, row?.status, rows]);

  const shown = useMemo(() => rows.filter(r =>
    filter === "todas" || (filter === "pendentes" && r.status !== "validated") || (filter === "validadas" && r.status === "validated") ||
    (filter === "lacunas" && r.ai_status !== "atendida")), [rows, filter]);

  const save = async () => {
    if (!reviewer.trim()) { setMsg("Informe seu nome para validar."); return; }
    setReviewerLS(reviewer);
    await api.put(`${base}/tasks/${sel}/validation`, { reviewer, na, note, criteria: Object.entries(draft).map(([id, v]) => ({ id, ...v })) });
    await load(); setMsg(`Validado: ${sel} agora conta na nota.`);
    const i = shown.findIndex(r => r.task.id === sel);
    if (i >= 0 && i + 1 < shown.length) setSel(shown[i + 1].task.id);
  };

  let lastGroup = "";
  return (
    <div className="split">
      <aside className="card side">
        <select value={filter} onChange={e => setFilter(e.target.value)}>
          <option value="todas">Todas ({rows.length})</option>
          <option value="pendentes">Pendentes ({rows.filter(r => r.status !== "validated").length})</option>
          <option value="validadas">Validadas ({rows.filter(r => r.status === "validated").length})</option>
          <option value="lacunas">Parciais e ausentes</option>
        </select>
        <ul className="tasklist">
          {shown.map(r => {
            const head = r.task.group !== lastGroup ? (lastGroup = r.task.group) : null;
            return (
              <li key={r.task.id}>
                {head && <div className="group-head">{r.task.group} · {r.task.group_name}</div>}
                <button className={sel === r.task.id ? "sel" : ""} onClick={() => { setSel(r.task.id); setMsg(""); }}>
                  <span className={"dot " + (r.status === "validated" ? "ok" : r.ai_status || "none")} />
                  <code>{r.task.id}</code> {r.task.name_pt}
                </button>
              </li>
            );
          })}
        </ul>
      </aside>
      {row && (
        <section className="card">
          <div className="row between">
            <div>
              <div className="muted small">{row.task.practice} · {row.task.practice_name_pt}</div>
              <h2><code>{row.task.id}</code> {row.task.name_pt}</h2>
            </div>
            <button onClick={async () => { await api.post(`${base}/analysis/tasks/${row.task.id}`); load(); }}>Reanalisar esta tarefa</button>
          </div>
          <blockquote className="official">{row.task.text}</blockquote>
          {row.analyzed ? (
            <p><span className={"tag " + row.ai_status}>{STATUS_LABEL[row.ai_status!]}</span> {row.ai_summary}
              <span className="muted small"> · {row.ai_provider} · confiança {Math.round((row.ai_confidence || 0) * 100)}%
                {row.discarded_quotes ? ` · ${row.discarded_quotes} citação(ões) inventada(s) descartada(s)` : ""}</span></p>
          ) : <p className="muted">Tarefa ainda não analisada. Você pode validar manualmente.</p>}

          {(row.criteria.length ? row.criteria : row.task.criteria.map(c => ({ ...c, expected: c.evidence } as any))).map((c: any) => (
            <div key={c.id} className="crit">
              <div className="row between">
                <div><code className="small">{c.id}</code> {c.text} <span className="muted small">(espera: {EVIDENCE_LABEL[c.expected]})</span></div>
                {c.ai_status && <span className={"tag " + c.ai_status}>IA: {STATUS_LABEL[c.ai_status]}</span>}
              </div>
              {c.quote_verified && c.context && (
                <div className="evidence">
                  <div className="small muted">📄 {c.doc_name}{c.page ? `, p. ${c.page}` : ""} · {EVIDENCE_LABEL[c.evidence_class]} · citação conferida ✓
                    {c.evidence_class.startsWith("registro") && ` · data ${c.has_date ? "✓" : "✗"} · resultado ${c.has_result ? "✓" : "✗"}`}</div>
                  <p>{c.context.before}<mark>{c.context.match}</mark>{c.context.after}</p>
                </div>
              )}
              {c.evidence_mismatch && <p className="warn small">⚠ O critério pede registro de execução, mas a citação vem de uma política: ela diz que a prática existe, não prova que foi executada.</p>}
              {c.discarded_quote && <p className="error small">Citação da IA descartada (não existe no texto): “{c.discarded_quote}”</p>}
              {c.declaration && (
                <div className="declaration small"><b>Declaração na entrevista</b>{c.declaration.respondent && ` (${c.declaration.respondent})`}: “{c.declaration.answer}”</div>
              )}
              {draft[c.id] && (
                <div className="row decide">
                  <select value={draft[c.id].status} onChange={e => setDraft({ ...draft, [c.id]: { ...draft[c.id], status: e.target.value as CritStatus } })}>
                    <option value="atende">Atende</option><option value="parcial">Parcial</option><option value="nao">Não atende</option>
                  </select>
                  <select value={draft[c.id].evidence} onChange={e => setDraft({ ...draft, [c.id]: { ...draft[c.id], evidence: e.target.value as Evidence } })}>
                    {Object.entries(EVIDENCE_LABEL).map(([k, v]) => <option key={k} value={k} disabled={!c.quote_verified && ["documento", "artefato", "registro"].includes(k)}>{v}</option>)}
                  </select>
                </div>
              )}
            </div>
          ))}

          <div className="validate">
            <label className="inline"><input type="checkbox" checked={na} onChange={e => setNa(e.target.checked)} /> Não se aplica (sai do cálculo)</label>
            <label>Observação do profissional<textarea value={note} onChange={e => setNote(e.target.value)} rows={2} /></label>
            <div className="row">
              <input placeholder="Seu nome (quem valida)" value={reviewer} onChange={e => setReviewer(e.target.value)} />
              <button className="primary" onClick={save}>{row.status === "validated" ? "Validar de novo" : "Validar"}</button>
              {row.status === "validated" && <button onClick={async () => { await api.del(`${base}/tasks/${row.task.id}/validation`); load(); }}>Desfazer validação</button>}
              {row.status === "validated" && <span className="muted small">Validada por {row.reviewer} · nota {row.score ?? "N/A"}{row.score != null && "%"}</span>}
            </div>
            {msg && <p className="ok-text">{msg}</p>}
          </div>
        </section>
      )}
    </div>
  );
}
