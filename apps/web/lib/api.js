"use client";
// Cliente da API. Erros viram exceção com o código da API (ex.: "papel_insuficiente").
export class ErroApi extends Error {
  constructor(status, codigo) { super(codigo); this.status = status; this.codigo = codigo; }
}
export async function api(caminho, { metodo = "GET", corpo } = {}) {
  const r = await fetch(`/api${caminho}`, {
    method: metodo,
    headers: corpo ? { "Content-Type": "application/json" } : {},
    body: corpo ? JSON.stringify(corpo) : undefined,
    credentials: "same-origin",
  });
  const dados = await r.json().catch(() => ({}));
  if (!r.ok) throw new ErroApi(r.status, typeof dados.detail === "string" ? dados.detail : `erro_${r.status}`);
  return dados;
}
export const MENSAGENS = {
  credenciais_invalidas: "E-mail ou senha não conferem.",
  papel_insuficiente: "Seu papel não permite esta ação.",
  modulo_nao_contratado: "Este módulo não está contratado.",
  empresa_desativada: "Esta empresa está desativada. Fale com o suporte.",
  email_em_uso: "Já existe um usuário com este e-mail.",
  slug_ou_email_em_uso: "Identificador ou e-mail já em uso.",
  nao_pode_rebaixar_a_si: "Você não pode rebaixar ou desativar a si mesmo.",
};
export const msg = (e) => MENSAGENS[e?.codigo] || "Não foi possível concluir. Tente de novo.";
