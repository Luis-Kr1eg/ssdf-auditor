import { useEffect, useState } from "react";
import { api } from "../api";
import type { Assessment } from "../types";
import Radar from "../components/charts/Radar";

export default function Relatorio({ a }: { a: Assessment }) {
  const [r, setR] = useState<any>(null);
  const [equipe, setEquipe] = useState(localStorage.getItem("equipe") || "");
  useEffect(() => { api.get(`/api/assessments/${a.id}/report`).then(setR); }, [a.id]);
  useEffect(() => { localStorage.setItem("equipe", equipe); }, [equipe]);
  if (!r) return <p className="muted">Gerando relatório…</p>;
  const s = r.score;
  const xlsx = `/api/assessments/${a.id}/report.xlsx?equipe=${encodeURIComponent(equipe)}`;
  return (
    <article className="card report">
      <div className="card no-print laudo-box">
        <h3>Laudo em Excel (formato da planilha de auditoria)</h3>
        <p className="muted small">Checklist preenchido (controles atuais, constatações, evidência objetiva, X em Atende / Atende parcialmente / Não atende / Não se aplica e plano de ação),
          abas de gráficos e o detalhe dos 126 critérios. Tarefas ainda não validadas saem como "pendente de validação".</p>
        <div className="row">
          <input style={{ flex: 1, minWidth: 260 }} placeholder="Equipe auditora (vazio = mantém a da planilha-modelo)" value={equipe} onChange={e => setEquipe(e.target.value)} />
          <a className="button primary" href={xlsx} download>Baixar laudo (.xlsx)</a>
        </div>
      </div>
      <div className="row between no-print"><span className="muted small">Texto redigido por: {r.narrative?.provider}</span><button onClick={() => window.print()}>Imprimir / salvar PDF</button></div>
      <h1>Relatório de prontidão NIST SP 800-218 (SSDF) v{r.catalog.version}</h1>
      <p className="muted">{r.assessment.org_name}{r.assessment.scope && ` · ${r.assessment.scope}`} · gerado em {new Date().toLocaleString("pt-BR")}</p>
      <div className="kpis">
        <div><b>{s.overall}%</b><span>nota validada</span></div>
        <div><b className="band">{s.band}</b><span>grau de maturidade</span></div>
        <div><b>{s.validated}/{s.total}</b><span>tarefas validadas</span></div>
      </div>
      <h2>Resumo executivo</h2>
      <p>{r.narrative?.summary}</p>
      <div className="grid2">
        <div><Radar axes={s.groups.map((g: any) => g.id)} series={[{ label: "Validado", values: s.groups.map((g: any) => g.score), color: "#1f5f8b" }]} size={260} /></div>
        <table className="table"><thead><tr><th>Grupo</th><th>Nota</th></tr></thead>
          <tbody>{s.groups.map((g: any) => <tr key={g.id}><td><b>{g.id}</b> {g.name}</td><td>{g.score}%</td></tr>)}</tbody></table>
      </div>
      {s.not_ready_reasons.length > 0 && <p><b>Por que ainda não está pronta:</b> {s.not_ready_reasons.join("; ")}.</p>}
      <h2>Pontos fortes</h2>
      {r.strengths.length ? <ul>{r.strengths.map((x: any) => <li key={x.id}><code>{x.id}</code> {x.name}: {x.score}% <span className="muted small">({Object.entries(x.evidence).map(([k, v]) => `${v} ${k}`).join(", ")})</span></li>)}</ul>
        : <p className="muted">Nenhuma tarefa validada com 80% ou mais.</p>}
      <h2>O que melhorar antes da auditoria externa</h2>
      <table className="table">
        <thead><tr><th>Prioridade</th><th>Tarefa</th><th>Nota</th><th>O que falta comprovar</th></tr></thead>
        <tbody>{r.gaps.map((g: any) => (
          <tr key={g.id}>
            <td><span className={"tag " + (g.priority === "alta" ? "ausente" : g.priority === "média" ? "parcial" : "atendida")}>{g.priority}</span></td>
            <td><code>{g.id}</code> {g.name}{g.status !== "validated" && <div className="muted small">pendente de validação</div>}</td>
            <td>{g.status === "validated" ? `${g.score}%` : <span className="muted" title="Sugestão da IA, ainda não conta na nota">IA: {g.basis}%</span>}</td>
            <td className="small"><ul>{g.missing.map((m: string) => <li key={m}>{m}</li>)}</ul>
              {g.declared_only.length > 0 && <div className="warn">Só declaração verbal: anexar o artefato.</div>}</td>
          </tr>))}
        </tbody>
      </table>
      {r.narrative?.improvements?.length > 0 && (<><h3>Recomendações redigidas</h3><ol>{r.narrative.improvements.map((x: string, i: number) => <li key={i}>{x}</li>)}</ol></>)}
      <h2>Metodologia</h2>
      <p className="small">Cada critério vale atende 1, parcial 0,5 ou não 0, limitado pelo tipo de evidência: documento, artefato técnico e registro com data e resultado têm peso cheio;
        registro incompleto e declaração verbal têm teto de 50%. A nota da tarefa é a média dos critérios e só conta após validação do profissional. Grupos e nota geral são médias simples das tarefas.
        Faixas: Inicial (&lt;20), Em estruturação (20–39), Definida (40–59), Parcialmente pronta (60–79), Pronta para auditoria externa (≥80, todos os grupos ≥60 e tudo validado).
        Fonte do catálogo: {r.catalog.framework} v{r.catalog.version} ({r.catalog.counts.practices} práticas, {r.catalog.counts.tasks} tarefas).</p>
      <h2>Aviso legal</h2>
      <p className="small disclaimer">{r.disclaimer}</p>
    </article>
  );
}
