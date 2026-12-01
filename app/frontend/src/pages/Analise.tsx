import { useEffect, useState } from "react";
import { api } from "../api";
import type { Assessment, TaskRow } from "../types";
import { STATUS_LABEL } from "../types";

export default function Analise({ a, next, goTask }: { a: Assessment; next: () => void; goTask: (id: string) => void }) {
  const [prog, setProg] = useState<any>(null);
  const [rows, setRows] = useState<TaskRow[]>([]);
  const [err, setErr] = useState("");
  const base = `/api/assessments/${a.id}`;
  const loadRows = () => api.get<TaskRow[]>(`${base}/tasks`).then(setRows);

  useEffect(() => {
    loadRows();
    let stop = false;
    const tick = async () => {
      const p = await api.get<any>(`${base}/analysis`).catch(() => null);
      if (stop) return;
      setProg(p);
      if (p?.running) { loadRows(); setTimeout(tick, 1000); } else loadRows();
    };
    tick();
    return () => { stop = true; };
  }, [a.id, prog?.running]);

  const start = async () => {
    setErr("");
    try { setProg(await api.post(`${base}/analysis`)); } catch (e: any) { setErr(e.message); }
  };
  const analyzed = rows.filter(r => r.analyzed);
  const count = (s: string) => analyzed.filter(r => r.ai_status === s).length;
  const discarded = analyzed.reduce((n, r) => n + (r.discarded_quotes || 0), 0);

  return (
    <section className="card">
      <div className="row between">
        <h2>🔎 Análise das 42 tarefas</h2>
        <div className="row">
          <button className={analyzed.length ? "" : "primary"} onClick={start} disabled={prog?.running}>{prog?.running ? "Analisando…" : analyzed.length ? "🔄 Analisar de novo" : "▶ Iniciar análise"}</button>
          <button className={analyzed.length ? "primary" : ""} onClick={next} disabled={!analyzed.length}>Validar →</button>
        </div>
      </div>
      <p className="muted">Para cada tarefa, a busca TF-IDF traz os trechos mais relevantes, a IA avalia critério a critério e devolve uma citação literal.
        O sistema confere se a citação existe no documento e descarta o que for inventado. Analisar de novo mantém as respostas da entrevista e volta as tarefas para "pendente".</p>
      {err && <p className="error">{err}</p>}
      {prog?.running && (
        <div className="progress"><div style={{ width: `${(100 * prog.done) / Math.max(prog.total, 1)}%` }} /><span>{prog.done}/{prog.total} · {prog.current}</span></div>
      )}
      {prog?.error && <p className="error">Erro: {prog.error}</p>}
      {prog?.warning && !prog.running && <div className="notice">⚠ {prog.warning}</div>}
      {!prog?.running && prog?.calls > 0 && <p className="muted small">Última análise: {prog.total} tarefas em {prog.calls} chamada(s) à IA.</p>}
      {analyzed.length > 0 && (
        <div className="kpis">
          <div><b>{count("atendida")}</b><span>atendidas</span></div>
          <div><b>{count("parcial")}</b><span>parciais</span></div>
          <div><b>{count("ausente")}</b><span>ausentes</span></div>
          <div><b>{discarded}</b><span>citações descartadas</span></div>
        </div>
      )}
      <table className="table">
        <thead><tr><th>Tarefa</th><th>Nome</th><th>Sugestão da IA</th><th>Critérios com citação</th><th>Projeção</th><th>Validação</th></tr></thead>
        <tbody>
          {rows.map(r => (
            <tr key={r.task.id} className="click" onClick={() => goTask(r.task.id)}>
              <td><code>{r.task.id}</code></td>
              <td>{r.task.name_pt}</td>
              <td>{r.analyzed ? <span className={"tag " + r.ai_status}>{STATUS_LABEL[r.ai_status!]}</span> : <span className="muted">-</span>}</td>
              <td>{r.analyzed ? `${r.criteria.filter(c => c.quote_verified).length}/${r.criteria.length}` : "-"}</td>
              <td>{r.projected != null ? `${r.projected}%` : "-"}</td>
              <td>{r.status === "validated" ? <span className="tag atendida">validada</span> : <span className="muted">pendente</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
