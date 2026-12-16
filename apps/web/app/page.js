"use client";
import { useEffect, useState } from "react";
import Casca, { useSessao } from "../componentes/Casca";
import { api, msg } from "../lib/api";
import { centavos } from "../lib/formato";

const CARTOES = [
  ["conversas_hoje", "Conversas hoje"], ["conversas_com_humano", "Com humano agora"], ["leads_abertos", "Leads abertos"],
  ["leads_hoje", "Leads novos hoje"], ["visitas_proximas", "Visitas futuras"], ["aprovacoes_pendentes", "Aprovações pendentes"],
  ["duvidas_abertas", "Dúvidas sem resposta"], ["achados_hoje", "Achados de auditoria hoje"], ["imoveis_disponiveis", "Imóveis disponíveis"],
];

function Visao() {
  const s = useSessao();
  const [r, setR] = useState(null);
  const [erro, setErro] = useState("");
  useEffect(() => { api("/painel/resumo").then(setR).catch((e) => setErro(msg(e))); }, []);
  return (
    <>
      <h1>Visão geral</h1>
      <p className="rotulo">{s.empresa.nome}{s.empresa.demo ? " — ambiente de demonstração (dados sintéticos)" : ""}</p>
      {erro && <p className="erro">{erro}</p>}
      <div className="grade">
        {CARTOES.map(([k, rot]) => (
          <div className="card" key={k}><div className="rotulo">{rot}</div><div className="numero">{r ? r[k] : "…"}</div></div>
        ))}
        <div className="card"><div className="rotulo">1ª resposta média (7 dias)</div>
          <div className="numero">{r ? (r.primeira_resposta_s_7d === null ? "—" : `${r.primeira_resposta_s_7d} s`) : "…"}</div></div>
        <div className="card"><div className="rotulo">Custo de IA hoje</div><div className="numero">{r ? centavos(r.custo_hoje_centavos) : "…"}</div></div>
      </div>
      <div className="card"><h2>Módulos contratados</h2><p>{[...s.modulos].join(" · ") || "nenhum"}</p></div>
    </>
  );
}
export default function Pagina() { return <Casca><Visao /></Casca>; }
