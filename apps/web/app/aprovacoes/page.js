"use client";
import { useCallback, useEffect, useState } from "react";
import Casca from "../../componentes/Casca";
import { api, msg } from "../../lib/api";
import { quando } from "../../lib/formato";

function Aprovacoes() {
  const [lista, setLista] = useState(null);
  const [aviso, setAviso] = useState("");
  const carregar = useCallback(() => api("/aprovacoes").then(setLista).catch((e) => setAviso(msg(e))), []);
  useEffect(() => { carregar(); }, [carregar]);
  async function decidir(a, aprovar) {
    const motivo = aprovar ? null : window.prompt("Motivo da rejeição:");
    if (!aprovar && !motivo) return;
    try { await api(`/aprovacoes/${a.id}`, { metodo: "POST", corpo: { aprovar, motivo } }); setAviso(aprovar ? "Aprovado e enviado." : "Rejeitado."); carregar(); }
    catch (e) { setAviso(msg(e)); }
  }
  return (
    <>
      <h1>Aprovações (AL4)</h1>
      <p className="rotulo">Ações que só acontecem depois de uma pessoa aprovar. Sua decisão fica registrada com seu nome.</p>
      <p role="status">{aviso}</p>
      {lista && lista.length === 0 && <div className="card"><p>Nada esperando aprovação.</p></div>}
      {(lista || []).map((a) => (
        <div className="card" key={a.id}>
          <p className="rotulo">{a.automacao} · pedido em {quando(a.pedido_em)}{a.sugestao ? " · sugestão (AL2)" : ""}</p>
          <p style={{ whiteSpace: "pre-wrap" }}>{a.acao.texto || JSON.stringify(a.acao)}</p>
          <div className="linha-acoes"><button className="primario" onClick={() => decidir(a, true)}>Aprovar</button>
            <button onClick={() => decidir(a, false)}>Rejeitar</button></div>
        </div>))}
    </>
  );
}
export default function Pagina() { return <Casca><Aprovacoes /></Casca>; }
