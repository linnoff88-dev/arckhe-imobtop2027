"use client";
import { useCallback, useEffect, useState } from "react";
import Casca from "../../componentes/Casca";
import { api, msg } from "../../lib/api";
import { quando } from "../../lib/formato";

const ROT = { agendada: "Agendada", confirmada: "✓ Confirmada", realizada: "✓ Realizada", cancelada: "✗ Cancelada", nao_compareceu: "✗ Não compareceu" };

function Agenda() {
  const [lista, setLista] = useState(null);
  const [aviso, setAviso] = useState("");
  const carregar = useCallback(() => api("/agenda?dias=30").then(setLista).catch((e) => setAviso(msg(e))), []);
  useEffect(() => { carregar(); }, [carregar]);
  async function estado(v, e) {
    if (e === "cancelada" && !window.confirm("Cancelar esta visita?")) return;
    try { await api(`/visitas/${v.id}/estado`, { metodo: "POST", corpo: { estado: e } }); setAviso("Atualizado."); carregar(); }
    catch (x) { setAviso(msg(x)); }
  }
  return (
    <>
      <h1>Agenda de visitas</h1>
      <p className="rotulo">Próximos 30 dias.</p>
      <p role="status">{aviso}</p>
      <div className="card" style={{ overflowX: "auto" }}><table>
        <thead><tr><th>Quando</th><th>Imóvel</th><th>Cliente</th><th>Corretor</th><th>Situação</th><th>Ações</th></tr></thead>
        <tbody>{(lista || []).map((v) => (
          <tr key={v.id}><td>{quando(v.inicio)}</td><td>{v.codigo} — {v.titulo}<br /><span className="rotulo">{v.bairro}</span></td>
            <td><a href={`/leads?id=${v.lead_id}`}>{v.cliente || "cliente"}</a></td><td>{v.corretor}</td><td>{ROT[v.estado]}</td>
            <td className="linha-acoes">{["agendada", "confirmada"].includes(v.estado) && (<>
              {v.estado === "agendada" && <button onClick={() => estado(v, "confirmada")}>Confirmar</button>}
              <button onClick={() => estado(v, "realizada")}>Realizada</button>
              <button onClick={() => estado(v, "cancelada")}>Cancelar</button></>)}</td></tr>))}</tbody></table>
        {lista && lista.length === 0 && <p className="rotulo">Nenhuma visita no período.</p>}
      </div>
    </>
  );
}
export default function Pagina() { return <Casca><Agenda /></Casca>; }
