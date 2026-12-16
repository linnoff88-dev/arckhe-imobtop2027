"""T2.04: C6.03 (conflito de horário) e C6.05 (lembrete sai uma vez e respeita descadastro)."""
from __future__ import annotations

import datetime as dt
import threading
from zoneinfo import ZoneInfo

import pytest

from modulos.agenda import servicos as ag
from modulos.crm import servicos as crm
from modulos.nucleo import db
from modulos.vigia import saida
from modulos.vigia.fila import processar_uma
from tests.conftest import super_cx
from tests.vigia.canal_arquivo import CanalArquivo

SP = ZoneInfo("America/Sao_Paulo")
AMANHA_10H = dt.datetime.combine(dt.date.today() + dt.timedelta(days=1), dt.time(10), SP)


def _lead(eid, tel):
    with db.empresa(eid) as cx:
        c, _ = crm.contato(cx, eid, telefone=tel, origem="whatsapp")
        cx.execute("insert into imob.conversa(empresa_id,contato_id,canal) values (%s,%s,'arquivo')", (eid, c["id"]))
        return crm.lead_aberto(cx, eid, c["id"], "whatsapp")[0]


def _agendar(eid, lead, imovel, inicio, corretor=None):
    with db.empresa(eid) as cx:
        return ag.agendar(cx, eid, lead["id"], imovel, inicio, "ia", corretor_id=corretor)


def test_mesmo_corretor_mesmo_horario_so_um(emp):
    a = _lead(emp["id"], "41977770001")
    b = _lead(emp["id"], "41977770002")
    cor = emp["corretores"][0]
    _agendar(emp["id"], a, emp["imoveis"][0], AMANHA_10H, cor)
    with pytest.raises(ag.HorarioOcupado):
        _agendar(emp["id"], b, emp["imoveis"][1], AMANHA_10H + dt.timedelta(minutes=30), cor)
    _agendar(emp["id"], b, emp["imoveis"][1], AMANHA_10H + dt.timedelta(hours=1), cor)  # encostado: pode


def test_conflito_concorrente_so_um_vence(emp):
    leads = [_lead(emp["id"], f"4197777100{i}") for i in range(4)]
    cor = emp["corretores"][1]
    ok, ocupado = [], []

    def tenta(l):
        try:
            _agendar(emp["id"], l, emp["imoveis"][0], AMANHA_10H, cor)
            ok.append(l)
        except ag.HorarioOcupado:
            ocupado.append(l)
    th = [threading.Thread(target=tenta, args=(l,)) for l in leads]
    [t.start() for t in th]
    [t.join() for t in th]
    assert len(ok) == 1 and len(ocupado) == 3


def test_cancelada_libera_horario_e_livres_refletem(emp):
    a = _lead(emp["id"], "41977772001")
    cor = emp["corretores"][2]
    v = _agendar(emp["id"], a, emp["imoveis"][0], AMANHA_10H, cor)
    with db.empresa(emp["id"]) as cx:
        assert AMANHA_10H not in ag.horarios_livres(cx, cor, AMANHA_10H.date())
        ag.mudar_estado(cx, emp["id"], v["id"], "cancelada", "cliente")
        assert AMANHA_10H in ag.horarios_livres(cx, cor, AMANHA_10H.date())
    b = _lead(emp["id"], "41977772002")
    _agendar(emp["id"], b, emp["imoveis"][0], AMANHA_10H, cor)


def test_fora_do_horario_e_imovel_indisponivel(emp):
    a = _lead(emp["id"], "41977773001")
    with pytest.raises(ag.HorarioOcupado):
        _agendar(emp["id"], a, emp["imoveis"][0], AMANHA_10H.replace(hour=22))
    with super_cx() as cx:
        cx.execute("update imob.imovel set status='vendido' where id=%s", (emp["imoveis"][2],))
    with pytest.raises(ag.ImovelIndisponivel):
        _agendar(emp["id"], a, emp["imoveis"][2], AMANHA_10H)


def test_agendar_move_funil(emp):
    a = _lead(emp["id"], "41977774001")
    _agendar(emp["id"], a, emp["imoveis"][0], AMANHA_10H)
    with super_cx() as cx:
        assert cx.execute("select etapa from imob.lead where id=%s", (a["id"],)).fetchone()["etapa"] == "visita_agendada"


def _rodar_lembretes():
    with super_cx() as cx:
        cx.execute("update imob.tarefa set proxima_em=now() where tipo='agenda.lembrete' and estado='pendente'")
    while processar_uma(["agenda.lembrete", "saida.enviar"]) is not None:
        pass


def test_lembrete_sai_uma_vez(tmp_path, emp):
    canal = CanalArquivo(tmp_path / "w.jsonl")
    saida.registrar_canal(canal)
    a = _lead(emp["id"], "41977775001")
    _agendar(emp["id"], a, emp["imoveis"][0], AMANHA_10H)
    _rodar_lembretes()
    _rodar_lembretes()
    with super_cx() as cx:  # mesmo que alguém reenfileire a tarefa com outra chave, a saída é única
        cx.execute("insert into imob.tarefa(empresa_id,tipo,chave,payload) select empresa_id,tipo,chave||'-2',payload from imob.tarefa where tipo='agenda.lembrete' and empresa_id=%s", (emp["id"],))
    _rodar_lembretes()
    assert canal.envios() == [f"lembrete:{_visita(emp['id'])}"]


def test_lembrete_respeita_descadastro(tmp_path, emp):
    canal = CanalArquivo(tmp_path / "w.jsonl")
    saida.registrar_canal(canal)
    a = _lead(emp["id"], "41977776001")
    _agendar(emp["id"], a, emp["imoveis"][0], AMANHA_10H)
    with db.empresa(emp["id"]) as cx:
        crm.descadastrar(cx, emp["id"], a["contato_id"], "cliente:sair")
    _rodar_lembretes()
    assert canal.envios() == []


def _visita(eid):
    with super_cx() as cx:
        return cx.execute("select id from imob.visita where empresa_id=%s", (eid,)).fetchone()["id"]
