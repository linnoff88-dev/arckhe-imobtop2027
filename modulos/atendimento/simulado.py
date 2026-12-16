"""Roteiro determinístico para o MotorFalso: imita um modelo que segue as instruções, por regras simples.
Serve para desenvolvimento, testes, avaliação e demonstração SEM chamar nenhuma API (P-01 aberta).
Não é o produto: com o modelo pago, o mesmo agente/validador/orquestrador roda igual."""
from __future__ import annotations

import datetime as dt
import json
import re
from decimal import Decimal

from modulos.motor.motor import MotorFalso, Perfil, Resposta, registrar_perfil, registrar_provedor

RE_QUARTOS = re.compile(r"(\d)\s*(?:quartos?|dormit[oó]rios?|qts?)\b", re.I)
RE_VAGAS = re.compile(r"(\d)\s*vagas?\b", re.I)
RE_PRECO = re.compile(r"at[ée]\s*(?:R\$\s*)?([\d.,]+)\s*(mil|k)?", re.I)
RE_BAIRRO = re.compile(r"\b(?:no|na|em|bairro)\s+((?:[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ú]+)(?:\s+(?:[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ú]+))?)")
RE_CODIGO = re.compile(r"\b([A-Z]{1,4}-?\d{1,6})\b")
RE_HORA_CLIENTE = re.compile(r"\b(?:[àa]s\s*)?([01]?\d|2[0-3])(?:h|:00|\s*horas?)\b", re.I)
HUMANO = re.compile(r"\b(corretor|atendente|humano|pessoa|gerente|reclama)", re.I)
VISITA = re.compile(r"\b(visit|agend|conhecer|ver o im[oó]vel|ver pessoalmente)", re.I)
BUSCA = re.compile(r"\b(compr|alug|apartamento|apto|casa|sobrado|quartos?|im[oó]vel|terreno|sala)", re.I)
TIPOS = {"apartamento": "apartamento", "apto": "apartamento", "casa": "casa", "sobrado": "sobrado",
         "terreno": "terreno", "sala": "sala", "loja": "loja"}
NAO_SEI = re.compile(r"\b(financ|permuta|fgts|aceita|desconto|documenta|escritura|itbi|condi[cç][aã]o)", re.I)


def _brl(v) -> str:
    d = Decimal(str(v)).quantize(Decimal("1"))
    return "R$ " + f"{int(d):,}".replace(",", ".")


def _ultimo(msgs, papel):
    for m in reversed(msgs):
        if m["papel"] == papel:
            return m
    return None


def _ferramentas_desde_cliente(msgs):
    """Resultados de ferramenta depois da última mensagem do cliente (= deste turno)."""
    out = []
    for m in reversed(msgs):
        if m["papel"] == "cliente":
            break
        if m["papel"] == "ferramenta":
            out.append(m)
    return list(reversed(out))


def _texto_cliente_turno(msgs) -> str:
    """Todas as mensagens do cliente desde a última resposta do assistente (mensagens picadas)."""
    partes = []
    for m in reversed(msgs):
        if m["papel"] == "assistente":
            break
        if m["papel"] == "cliente":
            partes.append(m["conteudo"])
    return " ".join(reversed(partes))


def _filtros(texto: str) -> dict:
    f = {}
    if re.search(r"\balug", texto, re.I):
        f["finalidade"] = "locacao"
    elif re.search(r"\bcompr", texto, re.I):
        f["finalidade"] = "venda"
    if m := RE_QUARTOS.search(texto):
        f["quartos_min"] = int(m.group(1))
    if m := RE_VAGAS.search(texto):
        f["vagas_min"] = int(m.group(1))
    if m := RE_PRECO.search(texto):
        num = m.group(1).replace(".", "").replace(",", ".")
        try:
            v = Decimal(num) * (1000 if m.group(2) else 1)
            f["preco_max"] = str(v)
        except Exception:  # noqa: BLE001
            pass
    bairros = [b for b in RE_BAIRRO.findall(texto) if b.lower() not in ("curitiba",)]
    if bairros:
        f["bairros"] = bairros[:3]
    tipos = sorted({v for k, v in TIPOS.items() if re.search(rf"\b{k}", texto, re.I)})
    if tipos:
        f["tipos"] = tipos
    return f


def _codigos_ofertados(msgs) -> list[str]:
    cods = []
    for m in msgs:
        if m["papel"] == "assistente":
            cods += re.findall(r"cód\. ([\w-]+)", m["conteudo"])
    return cods


def roteiro(msgs: list[dict], ferramentas: list[dict]) -> Resposta:
    res = _ferramentas_desde_cliente(msgs)
    texto = _texto_cliente_turno(msgs)
    nomes = [r["nome"] for r in res]

    # 3) já tenho resultados deste turno: escrevo a resposta a partir deles
    if res:
        ult = res[-1]
        dado = json.loads(ult["conteudo"])
        if ult["nome"] == "encaminhar_humano" or "encaminhar_humano" in nomes:
            return Resposta("Vou passar seu atendimento para um corretor, que continua por aqui em instantes.")
        if ult["nome"] == "registrar_duvida":
            return Resposta("Essa informação eu não tenho confirmada. Registrei sua pergunta e um corretor vai te responder.")
        if ult["nome"] == "buscar_imoveis":
            if not dado:
                return Resposta("Não encontrei imóveis com esses critérios agora. Quer ajustar bairro, valor ou número de quartos?")
            linhas = []
            for x in dado:
                preco = _brl(x["preco_venda"]) if x.get("preco_venda") else f"{_brl(x['preco_aluguel'])}/mês"
                q = f", {x['quartos']} quartos" if x.get("quartos") is not None else ""
                link = f" {x['url']}" if x.get("url") else ""
                bairro = "" if x["bairro"] and x["bairro"] in x["titulo"] else f" no {x['bairro']}"
                linhas.append(f"• cód. {x['codigo']}: {x['titulo']}{bairro}{q}, {preco}.{link}")
            return Resposta("Encontrei estas opções:\n" + "\n".join(linhas) + "\nQuer agendar uma visita a algum deles?")
        if ult["nome"] == "horarios_visita":
            cod, dado = dado.get("codigo"), dado.get("horarios", [])
            if not dado:
                return Resposta("Não há horário livre nesse dia. Quer tentar outro dia?")
            m = RE_HORA_CLIENTE.search(texto)
            if m:
                alvo = f"{int(m.group(1)):02d}:00"
                escolhido = next((h for h in dado if h.endswith(alvo)), None)
                if escolhido:
                    return Resposta("", ferramentas=[{"nome": "agendar_visita", "args": {"codigo": cod, "inicio": escolhido}}])
            opcoes = ", ".join(f"{h[8:10]}/{h[5:7]} às {h[11:16]}" for h in dado[:3])
            return Resposta(f"Tenho estes horários: {opcoes}. Qual fica melhor?")
        if ult["nome"] == "agendar_visita":
            if dado.get("ok"):
                h = dado["inicio"]
                return Resposta(f"Visita agendada: imóvel cód. {dado['codigo']}, dia {h[8:10]}/{h[5:7]} às {h[11:16]}. "
                                "O corretor vai te confirmar.")
            if dado.get("pendente"):
                h = dado["inicio"]
                return Resposta(f"Anotei o pedido de visita ao imóvel cód. {dado['codigo']}, dia {h[8:10]}/{h[5:7]} às {h[11:16]}. "
                                "Um corretor confirma com você em instantes.")
            return Resposta("Esse horário não está mais livre. Posso ver outros horários?")
        return Resposta("Certo. Como posso ajudar?")

    # 1) pedido de pessoa
    if HUMANO.search(texto):
        return Resposta("", ferramentas=[{"nome": "encaminhar_humano", "args": {"motivo": "cliente pediu atendimento humano"}}])
    # 2) pergunta que exige dado que o agente não tem
    if NAO_SEI.search(texto):  # condição comercial/documental: nunca responder por conta própria
        return Resposta("", ferramentas=[{"nome": "registrar_duvida", "args": {"pergunta": texto[:300]}}])
    # visita
    if VISITA.search(texto):
        cod = _codigo_pedido(msgs, texto)
        if cod:
            dia = (dt.date.today() + dt.timedelta(days=1)).isoformat()
            return Resposta("", ferramentas=[{"nome": "horarios_visita", "args": {"codigo": cod, "dia": dia}}])
        return Resposta("Claro! Qual imóvel você quer visitar? Pode me dizer o código.")
    # busca
    f = _filtros(texto)
    if f or BUSCA.search(texto):
        return Resposta("", ferramentas=[{"nome": "registrar_necessidade", "args": f},
                                         {"nome": "buscar_imoveis", "args": f}])
    return Resposta("Olá! Sou o assistente virtual da imobiliária. Você procura imóvel para comprar ou para alugar? "
                    "Em qual bairro e até qual valor?")


def _codigo_pedido(msgs, texto) -> str | None:
    ofertados = _codigos_ofertados(msgs)
    for c in RE_CODIGO.findall(texto):
        if c in ofertados or not ofertados:
            return c
    if m := re.search(r"\b(primeiro|1º|segundo|2º|terceiro|3º)\b", texto, re.I):
        i = {"primeiro": 0, "1º": 0, "segundo": 1, "2º": 1, "terceiro": 2, "3º": 2}[m.group(1).lower()]
        ultimos = [m2 for m2 in reversed(msgs) if m2["papel"] == "assistente" and "cód." in m2["conteudo"]]
        if ultimos:
            cods = re.findall(r"cód\. ([\w-]+)", ultimos[0]["conteudo"])
            return cods[i] if i < len(cods) else None
    return ofertados[-1] if len(set(ofertados)) == 1 else None


def instalar(nome: str = "simulado") -> Perfil:
    """Registra o provedor/perfil 'simulado' (tipo falso). Idempotente."""
    registrar_provedor(MotorFalso(nome, roteiro=roteiro))
    p = Perfil(nome, nome, "simulado-1", preco_entrada_por_milhao=Decimal("100"), preco_saida_por_milhao=Decimal("400"))
    registrar_perfil(p)
    return p
