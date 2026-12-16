"use client";
import { useCallback, useEffect, useState } from "react";
import Casca, { pode, useSessao } from "../../componentes/Casca";
import { api, msg } from "../../lib/api";

const PAPEIS = ["leitura", "corretor", "gestor", "dono"];

function Usuarios() {
  const s = useSessao();
  const dono = pode(s.usuario.papel, "dono");
  const [lista, setLista] = useState([]);
  const [aviso, setAviso] = useState({ erro: "", ok: "" });
  const carregar = useCallback(() => api("/empresa/usuarios").then(setLista).catch((e) => setAviso({ erro: msg(e), ok: "" })), []);
  useEffect(() => { carregar(); }, [carregar]);
  async function alterar(u, mudanca) {
    try { await api(`/empresa/usuarios/${u.id}`, { metodo: "PATCH", corpo: mudanca }); setAviso({ erro: "", ok: "Alterado." }); carregar(); }
    catch (e) { setAviso({ erro: msg(e), ok: "" }); }
  }
  async function criar(ev) {
    ev.preventDefault();
    const form = ev.currentTarget; const f = new FormData(form);
    try {
      await api("/empresa/usuarios", { metodo: "POST", corpo: Object.fromEntries(f) });
      form.reset(); setAviso({ erro: "", ok: "Usuário criado." }); carregar();
    } catch (e) { setAviso({ erro: msg(e), ok: "" }); }
  }
  return (
    <>
      <h1>Usuários</h1>
      <p role="status" className={aviso.erro ? "erro" : "ok"}>{aviso.erro || aviso.ok}</p>
      <div className="card">
        <table><thead><tr><th>Nome</th><th>E-mail</th><th>Papel</th><th>Situação</th></tr></thead>
          <tbody>{lista.map((u) => (
            <tr key={u.id}><td>{u.nome}</td><td>{u.email}</td>
              <td>{dono && u.id !== s.usuario.id ? (
                <select aria-label={`Papel de ${u.nome}`} value={u.papel} onChange={(e) => alterar(u, { papel: e.target.value })}>
                  {PAPEIS.map((p) => <option key={p}>{p}</option>)}</select>) : u.papel}</td>
              <td className="linha-acoes"><span className={`estado ${u.ativo ? "on" : "off"}`}>{u.ativo ? "✓ ativo" : "✗ inativo"}</span>
                {dono && u.id !== s.usuario.id && <button onClick={() => alterar(u, { ativo: !u.ativo })}>{u.ativo ? "Desativar" : "Reativar"}</button>}</td></tr>
          ))}</tbody></table>
      </div>
      {dono && (
        <form className="card" onSubmit={criar}>
          <h2>Novo usuário</h2>
          <label htmlFor="nome">Nome</label><input id="nome" name="nome" required minLength={2} />
          <label htmlFor="email">E-mail</label><input id="email" name="email" type="email" required />
          <label htmlFor="senha">Senha inicial (mínimo 10)</label><input id="senha" name="senha" type="password" required minLength={10} />
          <label htmlFor="papel">Papel</label>
          <select id="papel" name="papel" defaultValue="corretor">{PAPEIS.map((p) => <option key={p}>{p}</option>)}</select>
          <p><button className="primario" type="submit">Criar usuário</button></p>
        </form>
      )}
    </>
  );
}
export default function Pagina() { return <Casca><Usuarios /></Casca>; }
