"use client";
import { useEffect, useState } from "react";
import Casca from "../../componentes/Casca";
import { api, msg } from "../../lib/api";
import { centavos } from "../../lib/formato";

function Consumo() {
  const [d, setD] = useState(null);
  const [erro, setErro] = useState("");
  useEffect(() => { api("/consumo").then(setD).catch((e) => setErro(msg(e))); }, []);
  return (
    <>
      <h1>Consumo de IA</h1>
      {erro && <p className="erro">{erro}</p>}
      {d && (<>
        <div className="grade">
          <div className="card"><div className="rotulo">Hoje</div><div className="numero">{centavos(d.totais.hoje_centavos)}</div></div>
          <div className="card"><div className="rotulo">Este mês</div><div className="numero">{centavos(d.totais.mes_centavos)}</div></div>
          <div className="card"><div className="rotulo">Tokens no mês</div><div className="numero">{Number(d.totais.tokens_mes).toLocaleString("pt-BR")}</div></div>
          <div className="card"><div className="rotulo">Chamadas no mês</div><div className="numero">{d.totais.chamadas_mes}</div></div>
        </div>
        <div className="card"><h2>Por agente (mês)</h2><table>
          <thead><tr><th>Agente</th><th>Perfil</th><th>Chamadas</th><th>Custo</th></tr></thead>
          <tbody>{d.por_agente.map((a, i) => <tr key={i}><td>{a.agente}</td><td>{a.perfil}</td><td>{a.chamadas}</td><td>{centavos(a.centavos)}</td></tr>)}</tbody></table></div>
        <div className="card"><h2>Orçamento</h2><table>
          <thead><tr><th>Agente</th><th>Limite por dia</th><th>Limite por mês</th></tr></thead>
          <tbody>{d.orcamento.map((o, i) => <tr key={i}><td>{o.agente === "*" ? "todos" : o.agente}</td><td>{centavos(o.limite_dia_centavos)}</td><td>{centavos(o.limite_mes_centavos)}</td></tr>)}</tbody></table>
          {d.orcamento.length === 0 && <p className="erro">Sem orçamento cadastrado: a IA fica bloqueada (seguro por padrão).</p>}</div>
      </>)}
    </>
  );
}
export default function Pagina() { return <Casca><Consumo /></Casca>; }
