"use client";
import { useState } from "react";
import { api, msg } from "../../../lib/api";

export default function EntrarGlobal() {
  const [erro, setErro] = useState("");
  async function enviar(ev) {
    ev.preventDefault();
    const f = new FormData(ev.currentTarget);
    try {
      await api("/global/entrar", { metodo: "POST", corpo: { email: f.get("email"), senha: f.get("senha") } });
      window.location.href = "/global";
    } catch (e) { setErro(msg(e)); }
  }
  return (
    <main className="entrada"><div className="card">
      <h1>Operador da plataforma</h1>
      <form onSubmit={enviar}>
        <label htmlFor="email">E-mail</label><input id="email" name="email" type="email" required />
        <label htmlFor="senha">Senha</label><input id="senha" name="senha" type="password" required />
        <p role="alert" className="erro">{erro}</p>
        <button className="primario" type="submit">Entrar</button>
      </form>
    </div></main>
  );
}
