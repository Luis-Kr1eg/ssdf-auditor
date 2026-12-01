import { useEffect, useState } from "react";
import { api } from "../api";
import type { Assessment } from "../types";

const initials = (s: string) => s.split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]?.toUpperCase()).join("") || "?";

export default function Inicio({ onOpen, current, onDeleted }: {
  onOpen: (a: Assessment, tab?: "documentos" | "entrevista") => void; current: Assessment | null; onDeleted: (id: number) => void;
}) {
  const [list, setList] = useState<Assessment[]>([]);
  const [org, setOrg] = useState("");
  const [scope, setScope] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [toDelete, setToDelete] = useState<Assessment | null>(null);
  const load = () => api.get<Assessment[]>("/api/assessments").then(setList).catch(e => setErr(e.message));
  useEffect(() => { load(); }, []);

  const create = async (tab: "documentos" | "entrevista", demo = false) => {
    setErr(""); setBusy(true);
    try {
      const a = await api.post<Assessment>("/api/assessments", { org_name: demo ? "ACME Software (demo fictícia)" : org, scope: demo ? "Portal acme-portal v3" : scope });
      if (demo) await api.post(`/api/assessments/${a.id}/samples`);
      onOpen({ ...a, documents: demo ? 6 : 0 }, tab);
    } catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };

  const remove = async () => {
    const a = toDelete;
    if (!a) return;
    setErr("");
    try { await api.del(`/api/assessments/${a.id}`); onDeleted(a.id); load(); }
    catch (e: any) { setErr(e.message); }
    finally { setToDelete(null); }
  };

  return (
    <>
      <section className="hero">
        <h1>Olá! 👋 Vamos avaliar a segurança do seu desenvolvimento?</h1>
        <p>Este assistente compara as práticas da sua empresa com o NIST SSDF (42 tarefas). Você pode enviar os documentos de uma vez
          ou conversar com a IA, uma pergunta por vez. No fim, sai um laudo em Excel pronto para revisar.</p>
        <div className="steps"><span>1 · Crie a avaliação</span><span>2 · Envie documentos ou converse</span><span>3 · Valide</span><span>4 · Baixe o laudo</span></div>
      </section>
      <div className="grid2">
        <section className="card">
          <h2>✨ Nova autoavaliação</h2>
          <label>Organização<input value={org} onChange={e => setOrg(e.target.value)} placeholder="Ex.: ACME Software Ltda." autoFocus /></label>
          <label>Escopo <span className="muted small">(opcional)</span><input value={scope} onChange={e => setScope(e.target.value)} placeholder="Ex.: Portal do cliente v3" /></label>
          <p className="muted small">Como você prefere começar? Dá para combinar os dois depois.</p>
          <div className="flows">
            <div className="flow">
              <span className="fico">📂</span>
              <b>Enviar os documentos</b>
              <p className="muted small">Anexe as evidências de uma vez. A IA analisa as 42 tarefas e você só confere.</p>
              <button className="primary" disabled={!org.trim() || busy} onClick={() => create("documentos")}>Começar pelos documentos</button>
            </div>
            <div className="flow">
              <span className="fico">💬</span>
              <b>Conversar com a IA</b>
              <p className="muted small">Ela pergunta uma coisa por vez. Responda, anexe a prova ou pule.</p>
              <button className="primary" disabled={!org.trim() || busy} onClick={() => create("entrevista")}>Começar a entrevista</button>
            </div>
          </div>
          {!org.trim() && <p className="muted small">👆 Digite o nome da organização para liberar os botões.</p>}
          <div className="row">
            <button className="ghost" disabled={busy} onClick={() => create("documentos", true)}>🧪 Só quero testar (demo com documentos fictícios)</button>
          </div>
          {err && <p className="error">{err}</p>}
        </section>
        <section className="card">
          <h2>🗂️ Suas avaliações</h2>
          {list.length === 0 && (
            <div className="empty"><span className="big">📭</span>Nenhuma avaliação ainda.<br /><span className="small">Crie a primeira ao lado — leva menos de um minuto.</span></div>
          )}
          <ul className="list">
            {list.map(a => (
              <li key={a.id} className={current?.id === a.id ? "sel" : ""}>
                <div className="org">
                  <span className="initials">{initials(a.org_name)}</span>
                  <div style={{ minWidth: 0 }}>
                    <strong>{a.org_name}</strong>
                    <div className="muted small">{a.scope || "sem escopo"} · {a.documents} documento(s) · {new Date(a.created_at).toLocaleDateString("pt-BR")}</div>
                  </div>
                </div>
                <div className="row">
                  <button className="primary" onClick={() => onOpen(a)}>Abrir</button>
                  <button className="danger" title="Apagar esta avaliação" aria-label="Apagar esta avaliação" onClick={() => setToDelete(a)}>🗑️</button>
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>
      {toDelete && (
        <div className="overlay" onClick={() => setToDelete(null)}>
          <div className="dialog" role="dialog" aria-modal="true" onClick={e => e.stopPropagation()}>
            <span className="big">🗑️</span>
            <h3>Apagar "{toDelete.org_name}"?</h3>
            <p className="muted">Isso remove de vez a análise, a entrevista, a validação e os {toDelete.documents} documento(s) anexado(s). Não dá para desfazer.</p>
            <div className="row">
              <button onClick={() => setToDelete(null)} autoFocus>Cancelar</button>
              <button className="danger" onClick={remove}>Sim, apagar</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
