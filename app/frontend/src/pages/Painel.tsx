import { useEffect, useState } from "react";
import { api } from "../api";
import type { Assessment } from "../types";
import Radar from "../components/charts/Radar";
import Bars from "../components/charts/Bars";

export default function Painel({ a, goTask }: { a: Assessment; goTask: (id: string) => void }) {
  const [s, setS] = useState<any>(null);
  useEffect(() => { api.get(`/api/assessments/${a.id}/score`).then(setS); }, [a.id]);
  if (!s) return <p className="muted">Carregando…</p>;
  const axes = s.groups.map((g: any) => g.id);
  return (
    <div>
      <div className="kpis big">
        <div><b>{s.overall}%</b><span>nota validada</span></div>
        <div><b className="band">{s.band}</b><span>grau de maturidade</span></div>
        <div><b>{s.validated}/{s.total}</b><span>tarefas validadas</span></div>
        <div><b>{s.projected}%</b><span>projeção se aceitar a IA</span></div>
        <div><b>{s.declared_only}</b><span>tarefas só com declaração</span></div>
      </div>
      <p className={s.ready ? "ok-text" : "muted"}>{s.band_description}{s.not_ready_reasons.length > 0 && !s.ready && s.overall >= s.target ? "" : ""}</p>
      <div className="grid2">
        <section className="card">
          <h3>Radar por grupo</h3>
          <Radar axes={axes} series={[
            { label: "Projeção (IA, sem validação)", values: s.groups.map((g: any) => g.projected), color: "#9a7b2f", dashed: true },
            { label: "Validado", values: s.groups.map((g: any) => g.score), color: "#1f5f8b" },
          ]} />
          <div className="legend small"><span className="sw solid" /> validado <span className="sw dashed" /> projeção da IA (não conta na nota)</div>
          <ul className="list compact">{s.groups.map((g: any) => <li key={g.id}><span><b>{g.id}</b> {g.name}</span><span>{g.score}%</span></li>)}</ul>
        </section>
        <section className="card">
          <h3>Práticas (meta {s.target}%)</h3>
          <Bars target={s.target} items={s.groups.flatMap((g: any) => g.practices.map((p: any) => ({ label: p.id, sub: p.name, value: p.score })))} />
        </section>
      </div>
      <section className="card">
        <h3>Mapa das 42 tarefas</h3>
        <div className="heat">
          {s.tasks.map((t: any) => (
            <button key={t.id} onClick={() => goTask(t.id)} title={`${t.id} ${t.name}: ${t.score ?? "N/A"}${t.score != null ? "%" : ""} (${t.status === "validated" ? "validada" : "pendente"})`}
              className={"tile " + (t.score == null ? "na" : t.status !== "validated" ? "pending" : t.score >= 80 ? "hi" : t.score >= 40 ? "mid" : "lo")}>
              <code>{t.id}</code><span>{t.score == null ? "N/A" : t.status !== "validated" ? "—" : `${t.score}%`}</span>
            </button>
          ))}
        </div>
        <p className="muted small">Cinza = pendente de validação (vale 0 na nota). Clique para validar.</p>
      </section>
    </div>
  );
}
