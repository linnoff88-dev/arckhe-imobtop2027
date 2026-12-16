"use client";
import { useCallback, useEffect, useState } from "react";
import Casca from "../../componentes/Casca";
import { api, msg } from "../../lib/api";

const NIVEIS = { 1: "AL1 — rascunho", 2: "AL2 — sugere ao humano", 3: "AL3 — sombra (não envia)", 4: "AL4 — com aprovação", 5: "AL5 — autônoma, auditada" };

function Autonomia() {
  const [lista, setLista] = useState([]);
  const [aviso, setAviso] = useState("");
  const carregar = useCallback(() => api("/autonomia").then(setLista).catch((e) => setAviso(msg(e))), []);
  useEffect(() => { carregar(); }, [carregar]);
  async function definir(a, nivel) {
    try { await api(`/autonomia/${a.automacao}`, { metodo: "PUT", corpo: { nivel: Number(nivel) } }); setAviso("Nível alterado (registrado na trilha)."); carregar(); }
    catch (e) { setAviso(msg(e)); }
  }
  return (
    <>
      <h1>Autonomia das automações</h1>
      <p className="rotulo">Ações financeiras, contratuais, de crédito e cadastrais nunca passam de AL4 (teto no código).</p>
      <p role="status">{aviso}</p>
      <div className="card"><table>
        <thead><tr><th>Automação</th><th>Tipo</th><th>Teto</th><th>Nível</th></tr></thead>
        <tbody>{lista.map((a) => (
          <tr key={a.automacao}><td>{a.automacao}</td><td>{a.tipo}</td><td>AL{a.teto}</td>
            <td><select aria-label={`Nível de ${a.automacao}`} value={a.nivel} onChange={(e) => definir(a, e.target.value)}>
              {[1, 2, 3, 4, 5].filter((n) => n <= a.teto).map((n) => <option key={n} value={n}>{NIVEIS[n]}</option>)}</select></td></tr>))}</tbody></table></div>
    </>
  );
}
export default function Pagina() { return <Casca><Autonomia /></Casca>; }
