"use client";
import { useCallback, useEffect, useState } from "react";
import { api, msg } from "../../lib/api";

export default function Global() {
  const [empresas, setEmpresas] = useState(null);
  const [aberta, setAberta] = useState(null);
  const [modulos, setModulos] = useState([]);
  const [aviso, setAviso] = useState("");
  const carregar = useCallback(() => api("/global/empresas").then(setEmpresas).catch((e) => {
    if (e.status === 401) window.location.href = "/global/entrar"; else setAviso(msg(e));
  }), []);
  useEffect(() => { carregar(); }, [carregar]);
  const catalogo = ["nucleo", "motor", "imoveis", "crm", "agenda", "atendimento", "auditoria_comercial"];

  async function ativar(e, ligado) {
    if (!ligado && !window.confirm(`Desativar ${e.nome}? Usuários perdem o acesso e as automações param na hora.`)) return;
    try { await api(`/global/empresas/${e.id}/ativa`, { metodo: "POST", corpo: { ligado } }); carregar(); }
    catch (x) { setAviso(msg(x)); }
  }
  async function modulo(e, mid, ligado) {
    try { await api(`/global/empresas/${e.id}/modulos/${mid}`, { metodo: "POST", corpo: { ligado } }); setAviso(`${mid}: ${ligado ? "ligado" : "desligado"} em ${e.nome}`); carregar(); }
    catch (x) { setAviso(msg(x)); }
  }
  async function verUsuarios(e) {
    setAberta(e.id);
    try { setModulos(await api(`/global/empresas/${e.id}/usuarios`)); } catch (x) { setAviso(msg(x)); }
  }
  return (
    <main>
      <h1>Painel global</h1>
      <p className="rotulo">Toda leitura de dado de empresa feita aqui fica registrada na trilha daquela empresa.</p>
      <p role="status">{aviso}</p>
      <div className="grade">
        <div className="card"><div className="rotulo">Empresas</div><div className="numero">{empresas ? empresas.length : "…"}</div></div>
        <div className="card"><div className="rotulo">Ativas</div><div className="numero">{empresas ? empresas.filter((e) => e.ativa).length : "…"}</div></div>
        <div className="card"><div className="rotulo">Tarefas mortas</div><div className="numero">{empresas ? empresas.reduce((s, e) => s + Number(e.tarefas_mortas), 0) : "…"}</div></div>
        <div className="card"><div className="rotulo">Alertas abertos</div><div className="numero">{empresas ? empresas.reduce((s, e) => s + Number(e.alertas_abertos), 0) : "…"}</div></div>
      </div>
      <div className="card"><table>
        <thead><tr><th>Empresa</th><th>Situação</th><th>Usuários</th><th>Módulos</th><th>Ações</th></tr></thead>
        <tbody>{(empresas || []).map((e) => (
          <tr key={e.id}>
            <td>{e.nome}<br /><span className="rotulo">{e.slug}{e.demo ? " · demo" : ""}</span></td>
            <td><span className={`estado ${e.ativa ? "on" : "off"}`}>{e.ativa ? "✓ ativa" : "✗ desativada"}</span></td>
            <td>{e.usuarios}</td><td>{e.modulos_ligados}</td>
            <td className="linha-acoes">
              <button onClick={() => ativar(e, !e.ativa)}>{e.ativa ? "Desativar empresa" : "Reativar"}</button>
              <button onClick={() => verUsuarios(e)}>Usuários (auditado)</button>
              <select aria-label={`Ligar ou desligar módulo em ${e.nome}`} defaultValue=""
                onChange={(ev) => { const [m, l] = ev.target.value.split(":"); if (m) modulo(e, m, l === "1"); ev.target.value = ""; }}>
                <option value="">Módulo…</option>
                {catalogo.flatMap((m) => [<option key={m + 1} value={`${m}:1`}>ligar {m}</option>, <option key={m + 0} value={`${m}:0`}>desligar {m}</option>])}
              </select>
            </td>
          </tr>
        ))}</tbody></table></div>
      {aberta && (<div className="card"><h2>Usuários da empresa</h2>
        <table><thead><tr><th>E-mail</th><th>Papel</th><th>Situação</th></tr></thead>
          <tbody>{modulos.map((u) => <tr key={u.id}><td>{u.email}</td><td>{u.papel}</td><td>{u.ativo ? "✓ ativo" : "✗ inativo"}</td></tr>)}</tbody></table>
        <button onClick={() => setAberta(null)}>Fechar</button></div>)}
    </main>
  );
}
