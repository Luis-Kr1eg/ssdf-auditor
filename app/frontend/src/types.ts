export type CritStatus = "atende" | "parcial" | "nao";
export type Evidence = "documento" | "artefato" | "registro" | "registro_incompleto" | "declaracao" | "nenhuma";

export interface Assessment { id: number; org_name: string; scope: string; created_at: string; documents: number }
export interface Doc { id: number; filename: string; parser: string; evidence_class: string; meta: any; created_at: string }
export interface Criterion {
  id: string; text: string; expected: string; ai_status: CritStatus; quote: string; quote_verified: boolean;
  doc_name?: string; page?: number | null; evidence_class: Evidence; has_date?: boolean; has_result?: boolean;
  context?: { before: string; match: string; after: string } | null; discarded_quote?: string; evidence_mismatch?: boolean;
  declaration?: { status: CritStatus; answer: string; respondent: string } | null; status: CritStatus; evidence: Evidence;
}
export interface TaskInfo {
  id: string; text: string; name_pt: string; group: string; group_name: string; practice: string; practice_name: string;
  practice_name_pt: string; examples: string[]; expected_evidence: string[]; criteria: { id: string; text: string; evidence: string }[];
}
export interface TaskRow {
  task: TaskInfo; analyzed: boolean; ai_status?: string; ai_summary?: string; ai_confidence?: number; ai_provider?: string;
  discarded_quotes?: number; criteria: Criterion[]; status: string; na?: boolean; reviewer?: string; note?: string;
  score: number | null; projected?: number | null;
}

export const EVIDENCE_LABEL: Record<string, string> = {
  documento: "Documento", artefato: "Artefato técnico", registro: "Registro de execução",
  registro_incompleto: "Registro sem data/resultado (teto 50%)", declaracao: "Declaração verbal (teto 50%)", nenhuma: "Sem evidência",
};
export const STATUS_LABEL: Record<string, string> = { atende: "Atende", parcial: "Parcial", nao: "Não atende", atendida: "Atendida", ausente: "Ausente" };
