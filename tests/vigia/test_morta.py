"""C2.02: falha repetida vai para a fila morta e gera alerta; nunca passa do teto de tentativas."""
from __future__ import annotations

from modulos.nucleo import db
from modulos.vigia.fila import enfileirar, espera_s, manipulador, processar_uma
from tests.conftest import super_cx
from tests.vigia.conftest import liberar_agora, tarefa

CHAMADAS = []


@manipulador("teste.sempre_falha")
def _falha(cx, t):
    CHAMADAS.append(t.tentativas)
    raise RuntimeError("provedor fora do ar")


def test_vai_para_fila_morta_com_alerta(empresa):
    CHAMADAS.clear()
    with db.empresa(empresa) as cx:
        tid = enfileirar(cx, empresa, "teste.sempre_falha", "k1", max_tentativas=3)
    resultados = []
    for _ in range(6):
        liberar_agora(tid)
        resultados.append(processar_uma(["teste.sempre_falha"]))
    assert resultados == ["retentar", "retentar", "morta", None, None, None]
    assert CHAMADAS == [1, 2, 3], "passou do teto de tentativas"
    assert tarefa(tid)["estado"] == "morta"
    with super_cx() as cx:
        m = cx.execute("select * from imob.tarefa_morta where tarefa_id=%s", (tid,)).fetchall()
        a = cx.execute("select * from imob.alerta where empresa_id=%s and nivel='critico'", (empresa,)).fetchall()
    assert len(m) == 1 and "provedor fora do ar" in m[0]["erro"]
    assert len(a) == 1 and a[0]["referencia"] == f"tarefa:{tid}"


def test_espera_crescente_com_teto():
    assert [espera_s(n) for n in (1, 2, 3, 4)] == [2, 4, 8, 16]
    assert espera_s(50) == 15 * 60


def test_retentativa_respeita_espera(empresa):
    with db.empresa(empresa) as cx:
        tid = enfileirar(cx, empresa, "teste.sempre_falha", "k2", max_tentativas=5)
    liberar_agora(tid)
    assert processar_uma(["teste.sempre_falha"]) == "retentar"
    assert processar_uma(["teste.sempre_falha"]) is None, "pegou de novo antes da espera"


def test_sem_manipulador_nao_trava(empresa):
    with db.empresa(empresa) as cx:
        tid = enfileirar(cx, empresa, "teste.desconhecido", "k3", max_tentativas=1)
    liberar_agora(tid)
    assert processar_uma(["teste.desconhecido"]) == "morta"


def test_empresa_desativada_nao_processa(empresa):
    with db.empresa(empresa) as cx:
        tid = enfileirar(cx, empresa, "teste.sempre_falha", "k4")
    with super_cx() as cx:
        cx.execute("update imob.empresa set ativa=false where id=%s", (empresa,))
    liberar_agora(tid)
    assert processar_uma(["teste.sempre_falha"]) is None
    assert tarefa(tid)["estado"] == "pendente"
