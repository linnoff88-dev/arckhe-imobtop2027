"use client";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { api } from "../lib/api";

const Sessao = createContext(null);
export const useSessao = () => useContext(Sessao);
const NIVEL = { leitura: 1, corretor: 2, gestor: 3, dono: 4 };
export const pode = (papel, minimo) => (NIVEL[papel] || 0) >= NIVEL[minimo];

// Itens do menu: só aparecem se o papel permite (nada de botão que leva a 403).
const ITENS = [
  { href: "/", rotulo: "Visão geral", minimo: "leitura" },
  { href: "/conversas", rotulo: "Conversas", minimo: "corretor", modulo: "atendimento" },
  { href: "/leads", rotulo: "Leads", minimo: "corretor", modulo: "crm" },
  { href: "/agenda", rotulo: "Agenda", minimo: "corretor", modulo: "agenda" },
  { href: "/imoveis", rotulo: "Imóveis", minimo: "leitura", modulo: "imoveis" },
  { href: "/aprovacoes", rotulo: "Aprovações", minimo: "gestor" },
  { href: "/auditoria-comercial", rotulo: "Auditoria comercial", minimo: "gestor", modulo: "auditoria_comercial" },
  { href: "/consumo", rotulo: "Consumo de IA", minimo: "gestor" },
  { href: "/autonomia", rotulo: "Autonomia", minimo: "gestor" },
  { href: "/usuarios", rotulo: "Usuários", minimo: "gestor" },
  { href: "/auditoria", rotulo: "Trilha de auditoria", minimo: "gestor" },
];

export default function Casca({ children }) {
  const [sessao, setSessao] = useState(null);
  const caminho = usePathname();
  const roteador = useRouter();
  useEffect(() => {
    Promise.all([api("/eu"), api("/empresa/modulos")])
      .then(([eu, mods]) => setSessao({ ...eu, modulos: new Set(mods.filter((m) => m.ligado).map((m) => m.id)) }))
      .catch(() => roteador.replace("/entrar"));
  }, [roteador]);
  if (!sessao) return <main aria-busy="true">Carregando…</main>;
  const sair = async () => { await api("/auth/sair", { metodo: "POST" }); roteador.replace("/entrar"); };
  return (
    <Sessao.Provider value={sessao}>
      <div className="casca">
        <nav className="menu" aria-label="Menu principal">
          <div className="marca"><span>imob</span> {sessao.empresa.nome}</div>
          {ITENS.filter((i) => pode(sessao.usuario.papel, i.minimo) && (!i.modulo || sessao.modulos.has(i.modulo))).map((i) => (
            <a key={i.href} href={i.href} aria-current={caminho === i.href ? "page" : undefined}>{i.rotulo}</a>
          ))}
          <div className="rodape">
            {sessao.usuario.nome} · {sessao.usuario.papel}
            {sessao.empresa.demo ? " · DEMONSTRAÇÃO" : ""}<br />
            <button onClick={sair}>Sair</button>
          </div>
        </nav>
        <main>{children}</main>
      </div>
    </Sessao.Provider>
  );
}
