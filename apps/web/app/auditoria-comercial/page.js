"use client";
import { useCallback, useEffect, useState } from "react";
import Casca from "../../componentes/Casca";
import { api, msg } from "../../lib/api";

const LINK = { conversa: "/conversas?id=", lead: "/leads?id=" };

function AuditoriaComercial() {
  const [lista, setLista] = useState(null);
  const [aviso, setAviso] = useState("");
  const [rodando, setRodando] = useState(false);
  const carregar = useCallback(() => api("/achados").then(setLista).catch((e) => setAviso(msg(e))), []);
  useEffect(() => { carregar(); }, [carregar]);
  async function rodar() {
    setRodando(true);
    try { const r = await api("/achados/rodar", { metodo: "POST" }); setAviso(`Auditoria rodada: ${Object.values(r.por_regra).reduce((a, b) => a + b, 0)} casos.`); carregar(); }
    catch (e) { setAviso(msg(e)); } finally { setRodando(false); }
  }
  return (
    <>
      <h1>Auditoria comercial</h1>
      <p className="rotulo">Agente independente do atendimento: só lê e aponta. Não altera dados nem regras.</p>
      <p className="linha-acoes"><button className="primario" onClick={rodar} disabled={rodando}>{rodando ? "Rodando…" : "Rodar auditoria agora"}</button>
        <span role="status">{aviso}</span></p>
      <div className="card"><table>
        <thead><tr><th>Gravidade</th><th>Regra</th><th>Evidência</th><th>Ver</th></tr></thead>
        <tbody>{(lista || []).map((a, i) => {
          const [tipo, id] = a.referencia.split(":");
          return (<tr key={i}><td>{a.gravidade === "alta" ? "▲ alta" : a.gravidade === "media" ? "● média" : "○ baixa"}</td><td>{a.regra}</td>
            <td>{a.evidencia}</td><td>{LINK[tipo] ? <a href={LINK[tipo] + id}>abrir</a> : a.referencia}</td></tr>);
        })}</tbody></table>
        {lista && lista.length === 0 && <p className="rotulo">Nenhum achado hoje.</p>}</div>
    </>
  );
}
export default function Pagina() { return <Casca><AuditoriaComercial /></Casca>; }
