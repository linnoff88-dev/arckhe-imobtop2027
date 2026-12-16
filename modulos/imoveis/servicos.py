"""Imóveis: cadastro, alteração com histórico, busca. Regra dura: só status 'disponivel' aparece em busca,
recomendação ou resposta (C4.01). Todas as funções recebem conexão já no contexto da empresa."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

import psycopg
from pydantic import BaseModel, Field, model_validator

TIPOS = ("apartamento", "casa", "sobrado", "terreno", "sala", "loja", "galpao", "chacara", "outro")
STATUS = ("disponivel", "reservado", "vendido", "alugado", "inativo")
CAMPOS = ("codigo", "finalidade", "tipo", "titulo", "descricao", "cidade", "bairro", "endereco", "preco_venda",
          "preco_aluguel", "condominio", "iptu", "quartos", "suites", "banheiros", "vagas", "area_m2", "status", "url")


class Imovel(BaseModel):
    codigo: str = Field(min_length=1, max_length=40)
    finalidade: str = Field(pattern="^(venda|locacao|ambos)$")
    tipo: str = Field(pattern="^(" + "|".join(TIPOS) + ")$")
    titulo: str = Field(min_length=3, max_length=200)
    descricao: str = ""
    cidade: str = Field(min_length=2)
    bairro: str = Field(min_length=2)
    endereco: str | None = None
    preco_venda: Decimal | None = Field(default=None, gt=0)
    preco_aluguel: Decimal | None = Field(default=None, gt=0)
    condominio: Decimal | None = Field(default=None, ge=0)
    iptu: Decimal | None = Field(default=None, ge=0)
    quartos: int | None = Field(default=None, ge=0, le=50)
    suites: int | None = Field(default=None, ge=0, le=50)
    banheiros: int | None = Field(default=None, ge=0, le=50)
    vagas: int | None = Field(default=None, ge=0, le=50)
    area_m2: Decimal | None = Field(default=None, gt=0)
    status: str = Field(default="disponivel", pattern="^(" + "|".join(STATUS) + ")$")
    url: str | None = None
    fotos: list[str] = []

    @model_validator(mode="after")
    def preco_coerente(self):
        if self.finalidade in ("venda", "ambos") and self.preco_venda is None:
            raise ValueError("imóvel à venda precisa de preco_venda")
        if self.finalidade in ("locacao", "ambos") and self.preco_aluguel is None:
            raise ValueError("imóvel para locação precisa de preco_aluguel")
        return self


class Alteracao(BaseModel):
    titulo: str | None = None
    descricao: str | None = None
    preco_venda: Decimal | None = Field(default=None, gt=0)
    preco_aluguel: Decimal | None = Field(default=None, gt=0)
    condominio: Decimal | None = Field(default=None, ge=0)
    iptu: Decimal | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, pattern="^(" + "|".join(STATUS) + ")$")


def definir_ator(cx: psycopg.Connection, ator: str) -> None:
    """Quem está alterando (vai para o histórico pelo gatilho). Vale só nesta transação."""
    cx.execute("select set_config('app.ator', %s, true)", (ator,))


def criar(cx: psycopg.Connection, empresa_id, im: Imovel, origem: str = "manual") -> str:
    dados = im.model_dump(exclude={"fotos"})
    cols = list(dados) + ["empresa_id", "origem"]
    vals = list(dados.values()) + [empresa_id, origem]
    iid = cx.execute(f"insert into imob.imovel({','.join(cols)}) values ({','.join(['%s'] * len(cols))}) returning id",
                     vals).fetchone()["id"]
    for i, u in enumerate(im.fotos):
        cx.execute("insert into imob.imovel_foto(empresa_id,imovel_id,url,ordem) values (%s,%s,%s,%s)", (empresa_id, iid, u, i))
    return iid


def alterar(cx: psycopg.Connection, imovel_id, alt: dict[str, Any], ator: str) -> bool:
    alt = {k: v for k, v in alt.items() if k in CAMPOS and v is not None}
    if not alt:
        return False
    definir_ator(cx, ator)
    sets = ", ".join(f"{k} = %s" for k in alt)
    cur = cx.execute(f"update imob.imovel set {sets} where id = %s", (*alt.values(), imovel_id))
    return cur.rowcount == 1


def obter(cx: psycopg.Connection, imovel_id, so_disponivel: bool = False) -> dict | None:
    q = "select * from imob.imovel where id = %s" + (" and status = 'disponivel'" if so_disponivel else "")
    r = cx.execute(q, (imovel_id,)).fetchone()
    if r:
        r = dict(r)
        r.pop("busca", None)
        r["fotos"] = [x["url"] for x in cx.execute(
            "select url from imob.imovel_foto where imovel_id=%s order by ordem", (imovel_id,))]
    return r


def buscar(cx: psycopg.Connection, *, finalidade: str | None = None, tipos: list[str] | None = None,
           cidade: str | None = None, bairros: list[str] | None = None, preco_max: Decimal | None = None,
           quartos_min: int | None = None, vagas_min: int | None = None, texto: str | None = None,
           limite: int = 10, incluir_indisponiveis: bool = False) -> list[dict]:
    """Busca por filtros. `incluir_indisponiveis` só para o painel (gestão); NUNCA para agente/recomendação."""
    cond, args = [], []
    if not incluir_indisponiveis:
        cond.append("status = 'disponivel'")
    if finalidade == "venda":
        cond.append("finalidade in ('venda','ambos')")
        if preco_max is not None:
            cond.append("preco_venda <= %s"); args.append(preco_max)
    elif finalidade == "locacao":
        cond.append("finalidade in ('locacao','ambos')")
        if preco_max is not None:
            cond.append("preco_aluguel <= %s"); args.append(preco_max)
    if tipos:
        cond.append("tipo = any(%s)"); args.append(tipos)
    if cidade:
        cond.append("unaccent_ci(cidade) = unaccent_ci(%s)"); args.append(cidade)
    if bairros:
        cond.append("unaccent_ci(bairro) = any(select unaccent_ci(b) from unnest(%s::text[]) b)"); args.append(bairros)
    if quartos_min is not None:
        cond.append("quartos >= %s"); args.append(quartos_min)
    if vagas_min is not None:
        cond.append("vagas >= %s"); args.append(vagas_min)
    if texto:
        cond.append("busca @@ plainto_tsquery('portuguese', %s)"); args.append(texto)
    onde = (" where " + " and ".join(cond)) if cond else ""
    ordem = "coalesce(preco_venda, preco_aluguel)" if finalidade != "locacao" else "preco_aluguel"
    linhas = cx.execute(f"""select id, codigo, finalidade, tipo, titulo, cidade, bairro, preco_venda, preco_aluguel,
                                   condominio, iptu, quartos, suites, vagas, area_m2, status, url
                              from imob.imovel{onde} order by {ordem} nulls last, codigo limit %s""",
                        (*args, min(limite, 100))).fetchall()
    for l in linhas:
        l["foto"] = (cx.execute("select url from imob.imovel_foto where imovel_id=%s order by ordem limit 1",
                                (l["id"],)).fetchone() or {}).get("url")
    return linhas


def historico(cx: psycopg.Connection, imovel_id) -> list[dict]:
    return cx.execute("select campo, de, para, autor, em from imob.imovel_historico where imovel_id=%s order by id",
                      (imovel_id,)).fetchall()
