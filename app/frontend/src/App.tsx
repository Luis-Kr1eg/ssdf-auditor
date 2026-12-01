import { useEffect, useState } from "react";
import { api } from "./api";
import type { Assessment } from "./types";
import Inicio from "./pages/Inicio";
import Documentos from "./pages/Documentos";
import Analise from "./pages/Analise";
import Questionario from "./pages/Questionario";
import Entrevista from "./pages/Entrevista";
import Painel from "./pages/Painel";
import Relatorio from "./pages/Relatorio";

const TABS = [
  ["inicio", "Início", "🏠"], ["documentos", "Documentos", "📂"], ["analise", "Análise", "🔎"], ["entrevista", "Modo entrevista", "💬"],
  ["questionario", "Validação", "✅"], ["painel", "Painel", "📊"], ["relatorio", "Relatório / laudo", "📄"],
] as const;
type Tab = typeof TABS[number][0];

export default function App() {
  const [tab, setTab] = useState<Tab>("inicio");
  const [current, setCurrent] = useState<Assessment | null>(null);
  const [health, setHealth] = useState<any>(null);
  const [focusTask, setFocusTask] = useState<string | null>(null);

  useEffect(() => { api.get("/api/health").then(setHealth).catch(() => setHealth({ ok: false })); }, []);

  const open = (a: Assessment, to: Tab = "documentos") => { setCurrent(a); setTab(to); };
  const goTask = (id: string) => { setFocusTask(id); setTab("questionario"); };

  return (
    <div className="app">
      <header className="top">
        <div className="brand">
          <div className="logo">🛡️</div>
          <div>
            <strong>Auditor SSDF</strong>
            <span className="muted">NIST SP 800-218 v1.1 · autoavaliação assistida por IA</span>
          </div>
        </div>
        <div className="top-right">
          {current && <span className="pill org" title="Avaliação aberta">🏢 {current.org_name}</span>}
          {health && (
            <span className={"pill " + (health.ok === false || health.llm_provider === "mock" ? "warn" : "ok")} title="Provedor de IA configurado no .env">
              <i className="live" />
              {health.ok === false ? "API fora do ar" : health.llm_provider === "mock" ? "Modo sem IA (mock)" : `IA conectada · ${health.llm_model}`}
            </span>
          )}
        </div>
      </header>
      <nav className="tabs">
        {TABS.map(([id, label, ico]) => (
          <button key={id} className={tab === id ? "active" : ""} disabled={id !== "inicio" && !current}
            title={id !== "inicio" && !current ? "Crie ou abra uma avaliação primeiro" : label} onClick={() => setTab(id)}>
            <span className="ico">{ico}</span>{label}
          </button>
        ))}
      </nav>
      <main>
        {tab === "inicio" && <Inicio onOpen={open} current={current} onDeleted={id => { if (current?.id === id) setCurrent(null); }} />}
        {current && tab === "documentos" && <Documentos a={current} next={() => setTab("analise")} interview={() => setTab("entrevista")} />}
        {current && tab === "analise" && <Analise a={current} next={() => setTab("questionario")} goTask={goTask} />}
        {current && tab === "questionario" && <Questionario a={current} focus={focusTask} />}
        {current && tab === "entrevista" && <Entrevista a={current} goTask={goTask} />}
        {current && tab === "painel" && <Painel a={current} goTask={goTask} />}
        {current && tab === "relatorio" && <Relatorio a={current} />}
      </main>
      <footer className="muted small">
        IA só sugere · o código confere a citação e calcula a nota · o profissional valida. Diagnóstico preparatório, não substitui auditoria independente.
      </footer>
    </div>
  );
}
