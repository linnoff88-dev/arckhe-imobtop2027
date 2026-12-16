"""T2.03: C6.01 (primeira mensagem cria contato e lead com origem) e C6.02 (roleta conforme regra, com motivo)."""
from __future__ import annotations

import threading

import pytest

from modulos.crm import servicos as crm
from modulos.nucleo import db
from tests.conftest import super_cx


def _novo_lead(eid, tel, origem="whatsapp"):
    with db.empresa(eid) as cx:
        c, _ = crm.contato(cx, eid, telefone=tel, nome="Cliente", origem=origem)
        return crm.lead_aberto(cx, eid, c["id"], origem)


def test_numero_novo_cria_contato_e_lead_com_origem(emp):
    l, criado = _novo_lead(emp["id"], "(41) 98888-0001")
    assert criado and l["origem"] == "whatsapp" and l["etapa"] == "novo"
    with db.empresa(emp["id"]) as cx:
        c = cx.execute("select telefone, origem from imob.contato").fetchone()
        ev = cx.execute("select tipo, detalhe from imob.lead_evento where lead_id=%s", (l["id"],)).fetchall()
    assert c == {"telefone": "5541988880001", "origem": "whatsapp"}
    assert ev[0]["tipo"] == "criado" and ev[0]["detalhe"]["origem"] == "whatsapp"


def test_mesmo_numero_nao_duplica(emp):
    l1, _ = _novo_lead(emp["id"], "41988880002")
    l2, criado = _novo_lead(emp["id"], "+55 41 98888-0002", "site")
    assert l1["id"] == l2["id"] and not criado


def test_roleta_por_vez_reveza_e_registra_motivo(emp):
    donos = [_novo_lead(emp["id"], f"4198888100{i}")[0] for i in range(6)]
    assert [d["corretor_id"] for d in donos] == emp["corretores"] * 2
    assert all(d["roleta_motivo"].startswith("vez:") for d in donos)


def test_roleta_pula_inativo_e_quem_nao_recebe(emp):
    a, b, c = emp["corretores"]
    with db.empresa(emp["id"]) as cx:
        cx.execute("update imob.corretor set ativo=false where id=%s", (a,))
        cx.execute("update imob.corretor set recebe_leads=false where id=%s", (b,))
    assert {_novo_lead(emp["id"], f"4198888200{i}")[0]["corretor_id"] for i in range(3)} == {c}


def test_roleta_menos_abertos(emp):
    with super_cx() as cx:
        cx.execute("""update imob.empresa set config = config || '{"roleta":"menos_abertos"}' where id=%s""", (emp["id"],))
    l = [_novo_lead(emp["id"], f"4198888300{i}")[0] for i in range(3)]
    assert len({x["corretor_id"] for x in l}) == 3 and l[0]["roleta_motivo"].startswith("menos abertos")


def test_sem_corretor_disponivel_lead_fica_sem_dono_com_motivo(emp):
    with db.empresa(emp["id"]) as cx:
        cx.execute("update imob.corretor set ativo=false")
    l, _ = _novo_lead(emp["id"], "41988884000")
    assert l["corretor_id"] is None and l["roleta_motivo"] == "nenhum corretor disponível"


def test_roleta_concorrente_nao_repete_corretor(emp):
    res, erros = [], []

    def um(i):
        try:
            res.append(_novo_lead(emp["id"], f"4198888500{i}")[0]["corretor_id"])
        except Exception as e:  # noqa: BLE001
            erros.append(e)
    th = [threading.Thread(target=um, args=(i,)) for i in range(3)]
    [t.start() for t in th]
    [t.join() for t in th]
    assert not erros and sorted(map(str, res)) == sorted(map(str, emp["corretores"]))


def test_funil_perdido_exige_motivo_e_registra(emp):
    l, _ = _novo_lead(emp["id"], "41988886000")
    with pytest.raises(crm.CrmErro):
        with db.empresa(emp["id"]) as cx:
            crm.mudar_etapa(cx, emp["id"], l["id"], "perdido", "usuario:x")
    with db.empresa(emp["id"]) as cx:
        crm.mudar_etapa(cx, emp["id"], l["id"], "proposta", "usuario:x")
        crm.evento(cx, emp["id"], l["id"], "negociacao", "usuario:x", {"proposta": 480000})
        tipos = [e["tipo"] for e in cx.execute("select tipo from imob.lead_evento where lead_id=%s order by id", (l["id"],))]
    assert tipos == ["criado", "etapa", "negociacao"]


def test_descadastro_bloqueia_saidas_pendentes(emp):
    import json
    l, _ = _novo_lead(emp["id"], "41988887000")
    with db.empresa(emp["id"]) as cx:
        cx.execute("insert into imob.saida(empresa_id,chave,canal,destino,conteudo) values (%s,'x1','arquivo','5541988887000',%s)",
                   (emp["id"], json.dumps({"texto": "promo"})))
        n = crm.descadastrar(cx, emp["id"], l["contato_id"], "cliente:sair")
        assert n == 1 and not crm.pode_contatar(cx, l["contato_id"])
        assert cx.execute("select estado from imob.saida where chave='x1'").fetchone()["estado"] == "bloqueada"


def test_palavras_de_sair():
    for s in ("sair", "SAIR!", "pare", "não quero mais", "Parar."):
        assert crm.PALAVRAS_SAIR.match(s), s
    for s in ("quero sair de casa e comprar um apê", "parar na garagem"):
        assert not crm.PALAVRAS_SAIR.match(s), s
