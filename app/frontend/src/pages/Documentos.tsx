import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import type { Assessment, Doc } from "../types";
import { EVIDENCE_LABEL } from "../types";

const PARSER: Record<string, string> = { pdf: "PDF", docx: "Word", xlsx: "Excel", txt: "Texto", sbom: "SBOM", sarif: "SARIF", pipeline: "Pipeline CI/CD", json: "JSON", yaml: "YAML" };

export default function Documentos({ a, next, interview }: { a: Assessment; next: () => void; interview: () => void }) {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [cls, setCls] = useState("");
  const [over, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const base = `/api/assessments/${a.id}`;
  const load = () => api.get<Doc[]>(`${base}/documents`).then(setDocs);
  useEffect(() => { load(); }, [a.id]);

  const upload = async (files: FileList | null) => {
    if (!files) return;
    setBusy(true); setErr("");
    for (const f of Array.from(files)) {
      const fd = new FormData(); fd.append("file", f); fd.append("evidence_class", cls);
      try { await api.post(`${base}/documents`, fd); } catch (e: any) { setErr(`${f.name}: ${e.message}`); }
    }
    setBusy(false); if (input.current) input.current.value = ""; load();
  };

  return (
    <section className="card">
      <div className="row between">
        <h2>📂 Evidências</h2>
        <div className="row">
          <button onClick={interview}>💬 Prefiro o modo entrevista</button>
          <button className="primary" disabled={!docs.length} onClick={next}>Seguir para a análise →</button>
        </div>
      </div>
      <p className="muted">Aceita PDF, DOCX, XLSX, TXT/MD/LOG, SBOM (CycloneDX ou SPDX em JSON), SARIF e YAML de pipeline (GitHub Actions, GitLab CI).
        O tipo de evidência é sugerido pelo formato e você pode corrigir: <b>documento</b> (política, procedimento), <b>artefato técnico</b> (SBOM, pipeline, configuração)
        ou <b>registro de execução</b> (relatório, log, ata, PR), que só vale por inteiro com data e resultado.</p>
      <div className={"dropzone" + (over ? " over" : "")}
        onClick={() => !busy && input.current?.click()}
        onDragOver={e => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
        onDrop={e => { e.preventDefault(); setOver(false); if (!busy) upload(e.dataTransfer.files); }}>
        <span className="big">{busy ? "⏳" : "📥"}</span>
        {busy ? <span>Lendo arquivos…</span> : <span><b>Clique para escolher</b> ou arraste os arquivos para cá</span>}
        <div className="muted small">Pode mandar vários de uma vez</div>
        <input ref={input} type="file" multiple hidden onChange={e => upload(e.target.files)} disabled={busy} />
      </div>
      <div className="row">
        <select value={cls} onChange={e => setCls(e.target.value)} title="Tipo aplicado aos próximos arquivos enviados">
          <option value="">Tipo: detectar automaticamente</option>
          <option value="documento">Documento</option><option value="artefato">Artefato técnico</option><option value="registro">Registro de execução</option>
        </select>
        <button className="ghost" onClick={async () => { setBusy(true); await api.post(`${base}/samples`); setBusy(false); load(); }} disabled={busy}>🧪 Carregar amostras fictícias</button>
      </div>
      {err && <p className="error">{err}</p>}
      <table className="table">
        <thead><tr><th>Arquivo</th><th>Leitura</th><th>Tipo de evidência</th><th>Trechos</th><th>Detalhes</th><th></th></tr></thead>
        <tbody>
          {docs.map(d => (
            <tr key={d.id}>
              <td>{d.filename}</td>
              <td>{PARSER[d.parser] || d.parser}</td>
              <td>
                <select value={d.evidence_class} onChange={async e => { await api.patch(`${base}/documents/${d.id}`, { evidence_class: e.target.value }); load(); }}>
                  {["documento", "artefato", "registro"].map(c => <option key={c} value={c}>{EVIDENCE_LABEL[c]}</option>)}
                </select>
              </td>
              <td>{d.meta?.chunks ?? "-"}</td>
              <td className="small muted">
                {d.meta?.components != null && `${d.meta.components} componentes · `}
                {d.meta?.results != null && `${d.meta.results} achados · `}
                {d.meta?.security_tools?.length ? `${d.meta.security_tools.join(", ")} · ` : ""}
                {d.meta?.date && `data ${String(d.meta.date).slice(0, 10)}`}
              </td>
              <td><button className="link" onClick={async () => { await api.del(`${base}/documents/${d.id}`); load(); }}>remover</button></td>
            </tr>
          ))}
          {!docs.length && <tr><td colSpan={6} className="muted" style={{ textAlign: "center", padding: 20 }}>Nenhum documento ainda. Envie o primeiro acima 👆</td></tr>}
        </tbody>
      </table>
    </section>
  );
}
