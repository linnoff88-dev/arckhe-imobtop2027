"use client";
import { useCallback, useEffect, useState } from "react";
import Casca from "../../componentes/Casca";
import { api, msg } from "../../lib/api";
import { brl, ETAPAS, quando, ROTULO_ETAPA } from "../../lib/formato";

function Leads() {
  const [lista, setLista] = useState([]);
  const [etapa, setEtapa] = useState("");
  const [det, setDet] = useState(null);
  const [aviso, setAviso] = useState("");
  const carregar = useCallback(() => api("/leads" + (etapa ? `?etapa=${etapa}` : "")).then(setLista).catch((e) => setAviso(msg(e))), [etapa]);
  const abrir = useCallback((id) => api(`/leads/${id}`).then(setDet).catch((e) => setAviso(msg(e))), []);
  useEffect(() => { carregar(); const q = new URLSearchParams(window.location.search).get("id"); if (q) abrir(q); }, [carregar, abrir]);
  async function mudar(id, nova) {
    let motivo = null;
    if (nova === "perdido") { motivo = window.prompt("Motivo da perda (obrigatório):"); if (!motivo) return; }
    try { await api(`/leads/${id}`, { metodo: "PATCH", corpo: { etapa: nova, motivo_perda: motivo } }); setAviso("Etapa alterada."); carregar(); if (det) abrir(id); }
    catch (e) { setAviso(msg(e)); }
  }
  async function nota(ev) {
    ev.preventDefault(); const f = ev.currentTarget; const d = Object.fromEntries(new FormData(f));
    try { await api(`/leads/${det.lead.id}/eventos`, { metodo: "POST", corpo: { tipo: d.tipo, texto: d.texto, valor: d.valor ? Number(d.valor) : null } });
      f.reset(); setAviso("Registrado."); abrir(det.lead.id); } catch (e) { setAviso(msg(e)); }
  }
  return (
    <>
      <h1>Leads</h1>
      <p role="status">{aviso}</p>
      <div className="linha-acoes">
        <label htmlFor="etapa" style={{ margin: 0 }}>Etapa</label>
        <select id="etapa" value={etapa} onChange={(e) => setEtapa(e.target.value)} style={{ width: "auto" }}>
          <option value="">todas</option>{ETAPAS.map((x) => <option key={x} value={x}>{ROTULO_ETAPA[x]}</option>)}
        </select>
        <span className="rotulo">{lista.length} leads</span>
      </div>
      <div className="card" style={{ marginTop: ".8rem", overflowX: "auto" }}><table>
        <thead><tr><th>Cliente</th><th>Procura</th><th>Corretor</th><th>Origem</th><th>Etapa</th><th></th></tr></thead>
        <tbody>{lista.map((l) => (
          <tr key={l.id}>
            <td>{l.cliente || "—"}<br /><span className="rotulo">{quando(l.criado_em)}</span></td>
            <td>{[l.finalidade, (l.bairros || []).join(", "), l.quartos_min ? `${l.quartos_min}+ q` : null, l.preco_max ? `até ${brl(l.preco_max)}` : null].filter(Boolean).join(" · ") || "—"}</td>
            <td>{l.corretor || "sem corretor"}</td><td>{l.origem}</td>
            <td><select aria-label={`Etapa de ${l.cliente || "lead"}`} value={l.etapa} onChange={(e) => mudar(l.id, e.target.value)}>
              {ETAPAS.map((x) => <option key={x} value={x}>{ROTULO_ETAPA[x]}</option>)}</select></td>
            <td><button onClick={() => abrir(l.id)}>Detalhes</button></td>
          </tr>))}</tbody></table></div>
      {det && (
        <div className="card">
          <h2>{det.lead.cliente || "Lead"} · {ROTULO_ETAPA[det.lead.etapa]}</h2>
          <p className="rotulo">Corretor: {det.lead.corretor || "—"} · roleta: {det.lead.roleta_motivo || "—"}
            {det.conversa_id && <> · <a href={`/conversas?id=${det.conversa_id}`}>abrir conversa</a></>}</p>
          <h2>Visitas</h2>
          <ul>{det.visitas.length ? det.visitas.map((v) => <li key={v.id}>{quando(v.inicio)} — {v.codigo} {v.titulo} ({v.estado})</li>) : <li>nenhuma</li>}</ul>
          <h2>Histórico</h2>
          <ul>{det.eventos.map((e, i) => <li key={i}>{quando(e.em)} · {e.tipo} · {e.autor}{e.detalhe?.texto ? ` — ${e.detalhe.texto}` : ""}{e.detalhe?.valor ? ` (${brl(e.detalhe.valor)})` : ""}</li>)}</ul>
          <form onSubmit={nota}>
            <h2>Registrar</h2>
            <label htmlFor="tipo">Tipo</label>
            <select id="tipo" name="tipo"><option value="nota">nota</option><option value="proposta">proposta</option><option value="negociacao">negociação</option></select>
            <label htmlFor="texto-nota">Descrição</label><input id="texto-nota" name="texto" required maxLength={2000} />
            <label htmlFor="valor">Valor (opcional)</label><input id="valor" name="valor" type="number" min="1" step="1" />
            <p><button className="primario" type="submit">Registrar</button> <button type="button" onClick={() => setDet(null)}>Fechar</button></p>
          </form>
        </div>)}
    </>
  );
}
export default function Pagina() { return <Casca><Leads /></Casca>; }
