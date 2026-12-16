"""Motor de produção (o "EngineBridge" do produto). Separado dos motores de construção.

- Resolução: chamada > agente > empresa > global (env MOTOR_PADRAO). Devolve perfil, provedor, modelo e
  hash da configuração, gravado junto de cada uso.
- Provedores: só tipo "api" (contratada) ou "falso" (teste/dev). Tipo "assinatura" é recusado SEMPRE:
  assinatura de ferramenta de desenvolvimento não atende cliente (missão §17; regra do Nei).
- Alternativa: só a declarada no perfil; nunca troca silenciosa.
- Orçamento por empresa (e por agente) no dia e no mês: estourou → OrcamentoEstourado (o chamador passa
  a conversa a humano) + alerta.
- Uso: cada chamada grava empresa, agente, perfil, provedor, modelo, tokens e custo.
Nenhum adaptador HTTP real existe enquanto a P-01 (qual API paga) não for decidida.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Callable, Protocol

import psycopg

from modulos.nucleo.config import env


class MotorErro(Exception):
    pass


class Indisponivel(MotorErro):
    """Provedor fora do ar / limite de taxa: pode tentar a alternativa DECLARADA."""


class OrcamentoEstourado(MotorErro):
    pass


class ProvedorProibido(MotorErro):
    pass


@dataclass
class Resposta:
    texto: str
    ferramentas: list[dict] = field(default_factory=list)  # [{"nome":..., "args": {...}}]
    tokens_entrada: int = 0
    tokens_saida: int = 0


class Provedor(Protocol):
    nome: str
    tipo: str  # "api" | "falso" | "assinatura"

    def gerar(self, modelo: str, instrucoes: str, mensagens: list[dict], ferramentas: list[dict]) -> Resposta: ...


@dataclass(frozen=True)
class Perfil:
    nome: str
    provedor: str
    modelo: str
    esforco: str = "baixo"
    alternativa: str | None = None          # nome de OUTRO perfil, declarado
    preco_entrada_por_milhao: Decimal = Decimal("0")   # centavos de real por 1M tokens
    preco_saida_por_milhao: Decimal = Decimal("0")

    def hash(self) -> str:
        bruto = json.dumps(self.__dict__, default=str, sort_keys=True).encode()
        return hashlib.sha256(bruto).hexdigest()[:16]


# ------------------------------------------------------------------ motor falso (determinístico, sem rede)
class MotorFalso:
    """Responde por roteiro: função (mensagens, ferramentas) → Resposta. Sem roteiro, devolve eco.
    Contagem de tokens = palavras, para o custo ser previsível nos testes."""
    tipo = "falso"

    def __init__(self, nome: str = "falso", roteiro: Callable[[list[dict], list[dict]], Resposta] | None = None,
                 fora_do_ar: bool = False):
        self.nome, self.roteiro, self.fora_do_ar = nome, roteiro, fora_do_ar
        self.chamadas: list[dict] = []

    def gerar(self, modelo, instrucoes, mensagens, ferramentas) -> Resposta:
        self.chamadas.append({"modelo": modelo, "mensagens": mensagens})
        if self.fora_do_ar:
            raise Indisponivel(f"{self.nome} fora do ar (simulado)")
        r = self.roteiro(mensagens, ferramentas) if self.roteiro else Resposta(
            texto="eco: " + (mensagens[-1]["conteudo"] if mensagens else ""))
        if not r.tokens_entrada:
            r.tokens_entrada = sum(len(str(m.get("conteudo", "")).split()) for m in mensagens) + len(instrucoes.split())
        if not r.tokens_saida:
            r.tokens_saida = len(r.texto.split())
        return r


# ------------------------------------------------------------------ registro
PROVEDORES: dict[str, Provedor] = {}
PERFIS: dict[str, Perfil] = {
    "falso": Perfil("falso", "falso", "falso-1", preco_entrada_por_milhao=Decimal("100"),
                    preco_saida_por_milhao=Decimal("400")),
}


def registrar_provedor(p: Provedor) -> None:
    if p.tipo == "assinatura":
        raise ProvedorProibido(f"{p.nome}: assinatura não pode ser motor de produção")
    if p.tipo not in ("api", "falso"):
        raise ProvedorProibido(f"{p.nome}: tipo desconhecido {p.tipo}")
    PROVEDORES[p.nome] = p


def registrar_perfil(p: Perfil) -> None:
    PERFIS[p.nome] = p


registrar_provedor(MotorFalso())


def resolver(agente: str, chamada: str | None = None, por_agente: dict[str, str] | None = None,
             por_empresa: str | None = None) -> Perfil:
    """chamada > agente > empresa > global."""
    nome = chamada or (por_agente or {}).get(agente) or por_empresa or env("MOTOR_PADRAO", "falso")
    if nome not in PERFIS:
        raise MotorErro(f"perfil inexistente: {nome}")
    return PERFIS[nome]


# ------------------------------------------------------------------ orçamento e uso
def custo_centavos(p: Perfil, r: Resposta) -> Decimal:
    return (Decimal(r.tokens_entrada) * p.preco_entrada_por_milhao
            + Decimal(r.tokens_saida) * p.preco_saida_por_milhao) / Decimal(1_000_000)


def conferir_orcamento(cx: psycopg.Connection, empresa_id, agente: str) -> None:
    """Conexão no contexto da empresa. Sem orçamento cadastrado = bloqueado (seguro por padrão)."""
    lim = cx.execute("""select agente, limite_dia_centavos as dia, limite_mes_centavos as mes from imob.orcamento
                        where agente in ('*', %s)""", (agente,)).fetchall()
    if not lim:
        raise OrcamentoEstourado("empresa sem orçamento cadastrado")
    gasto = cx.execute("""select
          coalesce(sum(custo_centavos) filter (where criado_em >= date_trunc('day', now())), 0) as dia_total,
          coalesce(sum(custo_centavos) filter (where criado_em >= date_trunc('month', now())), 0) as mes_total,
          coalesce(sum(custo_centavos) filter (where agente = %s and criado_em >= date_trunc('day', now())), 0) as dia_ag,
          coalesce(sum(custo_centavos) filter (where agente = %s and criado_em >= date_trunc('month', now())), 0) as mes_ag
        from imob.uso_modelo""", (agente, agente)).fetchone()
    for l in lim:
        dia, mes = (gasto["dia_total"], gasto["mes_total"]) if l["agente"] == "*" else (gasto["dia_ag"], gasto["mes_ag"])
        if dia >= l["dia"] or mes >= l["mes"]:
            from modulos.nucleo import db  # transação própria: o alerta sobrevive ao erro
            with db.empresa(empresa_id) as c2:
                c2.execute("""insert into imob.alerta(empresa_id,nivel,origem,mensagem,referencia)
                              values (%s,'aviso','motor',%s,%s)""",
                           (empresa_id, f"orçamento de IA atingido ({l['agente']})", f"agente:{agente}"))
            raise OrcamentoEstourado(f"orçamento atingido: {l['agente']} dia={dia}/{l['dia']} mês={mes}/{l['mes']}")


def chamar(cx: psycopg.Connection, empresa_id, agente: str, instrucoes: str, mensagens: list[dict],
           ferramentas: list[dict] | None = None, perfil: Perfil | None = None,
           conversa_ref: str | None = None) -> tuple[Resposta, Perfil]:
    """Chamada governada: orçamento → provedor (→ alternativa declarada) → registro de uso."""
    perfil = perfil or resolver(agente)
    conferir_orcamento(cx, empresa_id, agente)
    tentados = []
    atual: Perfil | None = perfil
    while atual is not None:
        if atual.nome in tentados:
            raise MotorErro(f"ciclo de alternativas: {tentados}")
        tentados.append(atual.nome)
        prov = PROVEDORES.get(atual.provedor)
        if prov is None:
            raise MotorErro(f"provedor não registrado: {atual.provedor}")
        try:
            r = prov.gerar(atual.modelo, instrucoes, mensagens, ferramentas or [])
        except Indisponivel:
            if atual.alternativa is None:
                raise
            atual = PERFIS[atual.alternativa]
            continue
        # Transação própria, gravada na hora: a chamada já foi paga, e o registro não pode sumir se o turno
        # falhar depois (antes o rollback do turno apagava o gasto e o orçamento nunca estourava; revisão T1.13).
        from modulos.nucleo import db
        with db.empresa(empresa_id) as cu:
            cu.execute("""insert into imob.uso_modelo(empresa_id,agente,perfil,provedor,modelo,config_hash,
                          tokens_entrada,tokens_saida,custo_centavos,conversa_ref)
                          values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                       (empresa_id, agente, atual.nome, atual.provedor, atual.modelo, atual.hash(),
                        r.tokens_entrada, r.tokens_saida, custo_centavos(atual, r), conversa_ref))
        return r, atual
    raise MotorErro("sem perfil")
