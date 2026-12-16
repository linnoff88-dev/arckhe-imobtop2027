"use client";
import { useEffect, useState } from "react";
import Casca from "../../componentes/Casca";
import { api, msg } from "../../lib/api";

function Trilha() {
  const [linhas, setLinhas] = useState(null);
  const [erro, setErro] = useState("");
  useEffect(() => { api("/empresa/auditoria").then(setLinhas).catch((e) => setErro(msg(e))); }, []);
  return (
    <>
      <h1>Trilha de auditoria</h1>
      <p className="rotulo">Somente leitura. Cada linha é encadeada à anterior (não pode ser apagada pela aplicação).</p>
      {erro && <p className="erro">{erro}</p>}
      <div className="card"><table>
        <thead><tr><th>#</th><th>Quando</th><th>Quem</th><th>Ação</th><th>Alvo</th></tr></thead>
        <tbody>{(linhas || []).map((l) => (
          <tr key={l.seq}><td>{l.seq}</td><td>{new Date(l.em).toLocaleString("pt-BR")}</td><td>{l.ator}</td><td>{l.acao}</td><td>{l.alvo}</td></tr>
        ))}</tbody></table>
        {linhas && linhas.length === 0 && <p className="rotulo">Nenhum registro ainda.</p>}
      </div>
    </>
  );
}
export default function Pagina() { return <Casca><Trilha /></Casca>; }
