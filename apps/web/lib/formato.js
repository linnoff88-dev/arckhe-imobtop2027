export const brl = (v) => (v === null || v === undefined || v === "" ? "—" :
  Number(v).toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }));
export const centavos = (v) => (Number(v || 0) / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL", minimumFractionDigits: 2 });
export const quando = (v) => (v ? new Date(v).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "—");
export const ETAPAS = ["novo", "qualificado", "visita_agendada", "visitou", "proposta", "negociacao", "ganho", "perdido"];
export const ROTULO_ETAPA = { novo: "Novo", qualificado: "Qualificado", visita_agendada: "Visita agendada", visitou: "Visitou",
  proposta: "Proposta", negociacao: "Negociação", ganho: "✓ Ganho", perdido: "✗ Perdido" };
