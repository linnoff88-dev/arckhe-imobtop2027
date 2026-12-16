"use client";
import { useState } from "react";
import { api, msg } from "../../lib/api";

export default function Entrar() {
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  async function enviar(ev) {
    ev.preventDefault();
    setErro(""); setEnviando(true);
    const f = new FormData(ev.currentTarget);
    try {
      await api("/auth/entrar", { metodo: "POST", corpo: { email: f.get("email"), senha: f.get("senha") } });
      window.location.href = "/";
    } catch (e) { setErro(msg(e)); } finally { setEnviando(false); }
  }
  return (
    <main className="entrada">
      <div className="card">
        <h1>Entrar</h1>
        <form onSubmit={enviar}>
          <label htmlFor="email">E-mail</label>
          <input id="email" name="email" type="email" autoComplete="username" required />
          <label htmlFor="senha">Senha</label>
          <input id="senha" name="senha" type="password" autoComplete="current-password" required />
          <p role="alert" className="erro">{erro}</p>
          <button className="primario" type="submit" disabled={enviando}>{enviando ? "Entrando…" : "Entrar"}</button>
        </form>
      </div>
    </main>
  );
}
