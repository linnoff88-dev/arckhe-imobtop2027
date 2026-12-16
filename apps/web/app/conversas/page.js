"use client";
import { useCallback, useEffect, useState } from "react";
import Casca from "../../componentes/Casca";
import { api, msg } from "../../lib/api";
import { brl, quando, ROTULO_ETAPA } from "../../lib/formato";

const ESTADO = { ia: "IA atendendo", humano: "Com humano", encerrada: "Encerrada" };

function Conversas() {
  const [lista, setLista] = useState([]);
  const [sel, setSel] = useState(null);
  const [det, setDet] = useState(null);
  const [filtro, setFiltro] = useState("");
  const [aviso, setAviso] = useState("");
  const carregar = useCallback(() => api("/conversas" + (filtro ? `?estado=${filtro}` : "")).then(setLista).catch((e) => setAviso(msg(e))), [filtro]);
  const abrir = useCallback((id) => { setSel(id); api(`/conversas/${id}`).then(setDet).catch((e) => setAviso(msg(e))); }, []);
  useEffect(() => { carregar(); const q = new URLSearchParams(window.location.search).get("id"); if (q) abrir(q); }, [carregar, abrir]);
  async function acao(caminho, corpo) {
    try { await api(`/conversas/${sel}/${caminho}`, { metodo: "POST", corpo }); setAviso("Feito."); abrir(sel); carregar(); }
    catch (e) { setAviso(e.codigo === "assuma_a_conversa_antes" ? "Assuma a conversa antes de responder." : msg(e)); }
  }
  async function responder(ev) {
    ev.preventDefault(); const f = ev.currentTarget; const t = new FormData(f).get("texto");
    await acao("mensagens", { texto: t }); f.reset();
  }
  return (
    <>
      <h1>Conversas</h1>
      <p role="status">{aviso}</p>
      <div className="linha-acoes">
        <label htmlFor="filtro" style={{ margin: 0 }}>Mostrar</label>
        <select id="filtro" value={filtro} onChange={(e) => setFiltro(e.target.value)} style={{ width: "auto" }}>
          <option value="">todas</option><option value="humano">com humano</option><option value="ia">com a IA</option>
        </select>
      </div>
      <div className="duas">
        <div className="card lista">
          {lista.length === 0 && <p className="rotulo">Nenhuma conversa.</p>}
          {lista.map((c) => (
            <button key={c.id} className={`item ${sel === c.id ? "ativo" : ""}`} onClick={() => abrir(c.id)}>
              <strong>{c.cliente || "Cliente sem nome"}</strong> · {c.canal} · {ESTADO[c.estado]}
              <br /><span className="rotulo">{(c.ultima || "").slice(0, 80)}</span>
            </button>
          ))}
        </div>
        <div className="card">
          {!det && <p className="rotulo">Escolha uma conversa.</p>}
          {det && (<>
            <h2>{det.conversa.cliente || "Cliente"} <span className="rotulo">({det.conversa.telefone || "site"})</span></h2>
            <p className="rotulo">{ESTADO[det.conversa.estado]}{det.conversa.motivo_humano ? ` — ${det.conversa.motivo_humano}` : ""}
              {det.conversa.descadastrado ? " · ✗ descadastrado" : ""}</p>
            <div className="linha-acoes">
              {det.conversa.estado === "ia" && <button onClick={() => acao("assumir")}>Assumir conversa</button>}
              {det.conversa.estado === "humano" && <button onClick={() => acao("devolver")}>Devolver para a IA</button>}
              <a className="botao" href={`/leads?id=${det.conversa.lead_id}`}>Ver lead</a>
            </div>
            <div className="mensagens">
              {det.mensagens.map((m) => (
                <div key={m.id} className={`m ${m.direcao}`}>
                  <span className="rotulo">{m.autor} · {quando(m.em)}{m.validacao && m.validacao.startsWith("reprovada") ? " · resposta da IA reprovada pelo validador" : ""}</span>
                  <div>{m.texto}</div>
                </div>))}
            </div>
            {det.conversa.estado === "humano" && !det.conversa.descadastrado && (
              <form onSubmit={responder} className="linha-acoes">
                <label htmlFor="texto" className="sr">Resposta</label>
                <input id="texto" name="texto" placeholder="Escreva a resposta ao cliente" required maxLength={4000} />
                <button className="primario" type="submit">Enviar</button>
              </form>)}
            <h2 style={{ marginTop: "1rem" }}>O que o cliente procura</h2>
            <p>{det.necessidade ? [det.necessidade.finalidade, (det.necessidade.bairros || []).join(", "),
              det.necessidade.quartos_min ? `${det.necessidade.quartos_min}+ quartos` : null,
              det.necessidade.preco_max ? `até ${brl(det.necessidade.preco_max)}` : null].filter(Boolean).join(" · ") || "—" : "—"}</p>
            <h2>Imóveis recomendados</h2>
            <ul>{det.recomendacoes.map((x) => <li key={x.codigo}>{x.codigo} — {x.titulo} ({x.bairro}) {brl(x.preco_venda || x.preco_aluguel)}{x.status !== "disponivel" ? ` · ✗ ${x.status}` : ""}</li>)}</ul>
          </>)}
        </div>
      </div>
    </>
  );
}
export default function Pagina() { return <Casca><Conversas /></Casca>; }
