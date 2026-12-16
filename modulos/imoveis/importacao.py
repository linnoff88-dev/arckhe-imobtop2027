"""Importação de imóveis por planilha (CSV) e por XML (feed VRSync, padrão Viva Real/ZAP).

Regras:
- Chave do imóvel = `codigo` da imobiliária. Reimportar o mesmo arquivo não cria nada (C4.02).
- Linha inválida é rejeitada com motivo, sem derrubar o resto (C4.03).
- Código repetido dentro do arquivo: a primeira vale, as outras contam como `duplicados`.
- XML é o catálogo completo: imóvel de origem 'xml' que sumiu do feed fica 'inativo', nunca é apagado (C4.05).
- Mudança de preço/status passa pelo histórico com autor `importacao:<id>`.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation
from typing import Iterable

import psycopg
from pydantic import ValidationError

from . import servicos as im

LIMITE_BYTES = 20 * 1024 * 1024
TIPOS_VRSYNC = {
    "residential / apartment": "apartamento", "residential / home": "casa", "residential / condo": "casa",
    "residential / sobrado": "sobrado", "residential / land lot": "terreno", "commercial / office": "sala",
    "commercial / business": "loja", "commercial / industrial": "galpao", "residential / farm ranch": "chacara",
}
COMPARAVEIS = ("finalidade", "tipo", "titulo", "descricao", "cidade", "bairro", "endereco", "preco_venda",
               "preco_aluguel", "condominio", "iptu", "quartos", "suites", "banheiros", "vagas", "area_m2", "status", "url")


def _dec(v) -> Decimal | None:
    if v is None or str(v).strip() == "":
        return None
    s = str(v).strip().replace("R$", "").replace(" ", "")
    if "," in s:  # formato brasileiro 1.234,56
        s = s.replace(".", "").replace(",", ".")
    try:
        return Decimal(s)
    except InvalidOperation:
        raise ValueError(f"número inválido: {v!r}")


def _int(v) -> int | None:
    d = _dec(v)
    return None if d is None else int(d)


# ------------------------------------------------------------------ leitores → dicionários de Imovel
def ler_csv(conteudo: bytes) -> Iterable[tuple[int, dict]]:
    texto = conteudo.decode("utf-8-sig")
    amostra = texto[:2000]
    delim = ";" if amostra.count(";") > amostra.count(",") else ","
    for n, linha in enumerate(csv.DictReader(io.StringIO(texto), delimiter=delim), start=2):
        d = {k.strip().lower(): (v or "").strip() for k, v in linha.items() if k}
        yield n, {
            "codigo": d.get("codigo"), "finalidade": d.get("finalidade"), "tipo": d.get("tipo"),
            "titulo": d.get("titulo"), "descricao": d.get("descricao", ""), "cidade": d.get("cidade"),
            "bairro": d.get("bairro"), "endereco": d.get("endereco") or None,
            "preco_venda": _dec(d.get("preco_venda")), "preco_aluguel": _dec(d.get("preco_aluguel")),
            "condominio": _dec(d.get("condominio")), "iptu": _dec(d.get("iptu")),
            "quartos": _int(d.get("quartos")), "suites": _int(d.get("suites")), "banheiros": _int(d.get("banheiros")),
            "vagas": _int(d.get("vagas")), "area_m2": _dec(d.get("area_m2")), "status": d.get("status") or "disponivel",
            "fotos": [u for u in (d.get("fotos") or "").split("|") if u],
        }


def _t(el, caminho):
    x = el.find(caminho)
    return x.text.strip() if x is not None and x.text else None


def ler_xml_vrsync(conteudo: bytes) -> Iterable[tuple[int, dict]]:
    if b"<!DOCTYPE" in conteudo[:2000] or b"<!ENTITY" in conteudo:
        raise ValueError("XML com DOCTYPE/ENTITY recusado")
    raiz = ET.fromstring(conteudo)
    for el in raiz.iter():  # remove namespace
        if "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    for n, l in enumerate(raiz.iter("Listing"), start=1):
        trans = (_t(l, "TransactionType") or "").lower()
        finalidade = {"for sale": "venda", "for rent": "locacao", "sale/rent": "ambos"}.get(trans, trans or None)
        tipo_bruto = (_t(l, "Details/PropertyType") or "").lower()
        yield n, {
            "codigo": _t(l, "ListingID"), "finalidade": finalidade,
            "tipo": TIPOS_VRSYNC.get(tipo_bruto, "outro" if tipo_bruto else None),
            "titulo": _t(l, "Title"), "descricao": _t(l, "Details/Description") or "",
            "cidade": _t(l, "Location/City"), "bairro": _t(l, "Location/Neighborhood"),
            "endereco": _t(l, "Location/Address"),
            "preco_venda": _dec(_t(l, "Details/ListPrice")), "preco_aluguel": _dec(_t(l, "Details/RentalPrice")),
            "condominio": _dec(_t(l, "Details/PropertyAdministrationFee")), "iptu": _dec(_t(l, "Details/YearlyTax")),
            "quartos": _int(_t(l, "Details/Bedrooms")), "suites": _int(_t(l, "Details/Suites")),
            "banheiros": _int(_t(l, "Details/Bathrooms")), "vagas": _int(_t(l, "Details/Garage")),
            "area_m2": _dec(_t(l, "Details/LivingArea")),
            "status": "disponivel",
            "fotos": [i.text.strip() for i in l.findall("Media/Item") if i.text and i.get("medium", "image") == "image"],
        }


# ------------------------------------------------------------------ aplicação
def importar(cx: psycopg.Connection, empresa_id, nome_arquivo: str, conteudo: bytes, autor: str) -> dict:
    if len(conteudo) > LIMITE_BYTES:
        raise ValueError("arquivo maior que 20 MB")
    origem = "xml" if nome_arquivo.lower().endswith(".xml") else "planilha"
    leitor = ler_xml_vrsync if origem == "xml" else ler_csv
    imp_id = cx.execute("""insert into imob.importacao(empresa_id,origem,arquivo,arquivo_hash,autor)
                           values (%s,%s,%s,%s,%s) returning id""",
                        (empresa_id, origem, nome_arquivo, hashlib.sha256(conteudo).hexdigest(), autor)).fetchone()["id"]
    ator = f"importacao:{imp_id}"
    cont = {"novos": 0, "atualizados": 0, "sem_mudanca": 0, "rejeitados": 0, "duplicados": 0, "indisponibilizados": 0}
    relatorio, vistos = [], set()
    try:
        linhas = list(leitor(conteudo))
    except (ET.ParseError, ValueError, UnicodeDecodeError) as e:
        raise ValueError(f"arquivo ilegível: {e}")
    for n, bruto in linhas:
        cod = bruto.get("codigo")
        if cod and cod in vistos:
            cont["duplicados"] += 1
            relatorio.append({"linha": n, "codigo": cod, "resultado": "duplicado", "motivo": "código repetido no arquivo"})
            continue
        try:
            dados = im.Imovel(**bruto)
        except (ValidationError, ValueError) as e:
            cont["rejeitados"] += 1
            motivo = "; ".join(f"{'.'.join(map(str, x['loc'])) or 'linha'}: {x['msg']}" for x in e.errors()) \
                if isinstance(e, ValidationError) else str(e)
            relatorio.append({"linha": n, "codigo": cod, "resultado": "rejeitado", "motivo": motivo})
            continue
        vistos.add(dados.codigo)
        atual = cx.execute("select * from imob.imovel where codigo=%s", (dados.codigo,)).fetchone()
        if atual is None:
            im.criar(cx, empresa_id, dados, origem=origem)
            cont["novos"] += 1
            continue
        novo = dados.model_dump(exclude={"fotos"})
        mudou = {k: v for k, v in novo.items() if k in COMPARAVEIS and _norm(v) != _norm(atual[k])}
        if mudou:
            im.alterar(cx, atual["id"], mudou, ator)
            cont["atualizados"] += 1
        else:
            cont["sem_mudanca"] += 1
    if origem == "xml":
        im.definir_ator(cx, ator)
        sumidos = cx.execute("""update imob.imovel set status='inativo' where origem='xml' and status <> 'inativo'
                                and not (codigo = any(%s)) returning codigo""", (list(vistos),)).fetchall()
        # o gatilho registra no histórico com o ator desta transação
        cont["indisponibilizados"] = len(sumidos)
        relatorio += [{"codigo": s["codigo"], "resultado": "inativado", "motivo": "não veio no XML"} for s in sumidos]
    cx.execute("""update imob.importacao set novos=%s, atualizados=%s, sem_mudanca=%s, rejeitados=%s, duplicados=%s,
                  indisponibilizados=%s, relatorio=%s where id=%s""",
               (cont["novos"], cont["atualizados"], cont["sem_mudanca"], cont["rejeitados"], cont["duplicados"],
                cont["indisponibilizados"], json.dumps(relatorio, ensure_ascii=False), imp_id))
    cx.execute("select imob.auditar(%s,%s,'imovel.importar',%s,%s::jsonb)",
               (empresa_id, autor, nome_arquivo, json.dumps(cont)))
    return {"importacao_id": imp_id, **cont, "relatorio": relatorio}


def _norm(v):
    if isinstance(v, Decimal):
        return v.normalize()
    if v is None or v == "":
        return None
    try:
        return Decimal(str(v)).normalize() if not isinstance(v, str) else v
    except InvalidOperation:
        return v
