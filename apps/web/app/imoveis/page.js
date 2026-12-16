"use client";
import { useCallback, useEffect, useState } from "react";
import Casca, { pode, useSessao } from "../../componentes/Casca";
import { api, msg } from "../../lib/api";
import { brl } from "../../lib/formato";

function Imoveis() {
  const s = useSessao();
  const gestor = pode(s.usuario.papel, "gestor");
  const [lista, setLista] = useState(null);
  const [f, setF] = useState({ finalidade: "", bairro: "", todos: false });
  const [aviso, setAviso] = useState("");
  const carregar = useCallback(() => {
    const q = new URLSearchParams({ limite: "100" });
    if (f.finalidade) q.set("finalidade", f.finalidade);
    if (f.bairro) q.set("bairro", f.bairro);
    if (f.todos) q.set("incluir_indisponiveis", "true");
    api(`/imoveis?${q}`).then(setLista).catch((e) => setAviso(msg(e)));
  }, [f]);
  useEffect(() => { carregar(); }, [carregar]);
  async function importar(ev) {
    ev.preventDefault();
    const arq = ev.currentTarget.arquivo.files[0]; if (!arq) return;
    setAviso("Importando…");
    const r = await fetch(`/api/imoveis/importar?arquivo=${encodeURIComponent(arq.name)}`, { method: "POST", body: arq, credentials: "same-origin" });
    const d = await r.json().catch(() => ({}));
    setAviso(r.ok ? `Importação: ${d.novos} novos, ${d.atualizados} atualizados, ${d.sem_mudanca} sem mudança, ${d.rejeitados} rejeitados, ${d.duplicados} duplicados, ${d.indisponibilizados} inativados.`
      : `Falhou: ${d.detail || r.status}`);
    carregar();
  }
  return (
    <>
      <h1>Imóveis</h1>
      <p role="status">{aviso}</p>
      <div className="card linha-acoes">
        <label htmlFor="fin" style={{ margin: 0 }}>Finalidade</label>
        <select id="fin" style={{ width: "auto" }} value={f.finalidade} onChange={(e) => setF({ ...f, finalidade: e.target.value })}>
          <option value="">todas</option><option value="venda">venda</option><option value="locacao">locação</option></select>
        <label htmlFor="bairro" style={{ margin: 0 }}>Bairro</label>
        <input id="bairro" style={{ width: "12rem" }} value={f.bairro} onChange={(e) => setF({ ...f, bairro: e.target.value })} />
        {gestor && <label style={{ margin: 0 }}><input type="checkbox" style={{ width: "auto" }} checked={f.todos}
          onChange={(e) => setF({ ...f, todos: e.target.checked })} /> incluir indisponíveis</label>}
        <span className="rotulo">{lista ? `${lista.length} imóveis` : ""}</span>
      </div>
      {gestor && (
        <form className="card linha-acoes" onSubmit={importar}>
          <label htmlFor="arquivo" style={{ margin: 0 }}>Importar planilha (.csv) ou XML (VRSync)</label>
          <input id="arquivo" name="arquivo" type="file" accept=".csv,.xml" style={{ width: "auto" }} required />
          <button className="primario" type="submit">Importar</button>
        </form>)}
      <div className="card" style={{ overflowX: "auto" }}><table>
        <thead><tr><th>Código</th><th>Imóvel</th><th>Bairro</th><th>Quartos</th><th>Preço</th><th>Situação</th></tr></thead>
        <tbody>{(lista || []).map((i) => (
          <tr key={i.id}><td>{i.codigo}</td><td>{i.titulo}</td><td>{i.bairro}</td><td>{i.quartos ?? "—"}</td>
            <td>{i.preco_venda ? brl(i.preco_venda) : `${brl(i.preco_aluguel)}/mês`}</td>
            <td>{i.status === "disponivel" ? "✓ disponível" : `✗ ${i.status}`}</td></tr>))}</tbody></table></div>
    </>
  );
}
export default function Pagina() { return <Casca><Imoveis /></Casca>; }
