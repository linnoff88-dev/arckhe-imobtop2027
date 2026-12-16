"""C2.01: worker morto (SIGKILL) DEPOIS do efeito externo: a tarefa é retomada e o efeito acontece uma vez."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time

import pytest

from modulos.nucleo import db
from modulos.vigia import saida, vigia
from modulos.vigia.fila import processar_uma
from tests.conftest import super_cx
from tests.vigia.canal_arquivo import CanalArquivo
from tests.vigia.conftest import liberar_agora, tarefa

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _matar_no_meio(arquivo, empresa) -> tuple[int, int]:
    with db.empresa(empresa) as cx:
        sid = saida.agendar_envio(cx, empresa, "msg-1", "arquivo", "5511999990000", {"texto": "olá"})
        tid = cx.execute("select id from imob.tarefa where tipo='saida.enviar' and chave='msg-1'").fetchone()["id"]
    liberar_agora(tid, tempo_limite_s=1)
    p = subprocess.Popen([sys.executable, "-m", "tests.vigia.worker_teste", str(arquivo), "30"], cwd=RAIZ,
                         stdout=subprocess.PIPE, text=True)
    limite = time.time() + 20
    while time.time() < limite and not (arquivo.exists() and arquivo.read_text().strip()):
        time.sleep(0.05)
    assert arquivo.exists(), "worker não enviou"
    os.kill(p.pid, signal.SIGKILL)
    p.wait(5)
    return sid, tid


def _estado_saida(sid):
    with super_cx() as cx:
        return cx.execute("select estado, recibo from imob.saida where id=%s", (sid,)).fetchone()


@pytest.mark.parametrize("sabe_conferir", [True, False])
def test_worker_morto_efeito_unico(tmp_path, empresa, sabe_conferir):
    arquivo = tmp_path / "mundo.jsonl"
    sid, tid = _matar_no_meio(arquivo, empresa)
    assert tarefa(tid)["estado"] == "rodando"
    assert _estado_saida(sid)["estado"] == "enviando"

    time.sleep(1.2)  # passa o tempo limite sem batimento
    r = vigia.rodar_uma_vez()
    assert r["recuperadas"] >= 1
    assert tarefa(tid)["estado"] == "pendente"

    canal = CanalArquivo(arquivo, sabe_conferir=sabe_conferir)
    saida.registrar_canal(canal)
    liberar_agora(tid)
    assert processar_uma(["saida.enviar"]) == "feita"
    assert canal.envios() == ["msg-1"], "efeito externo duplicado"
    est = _estado_saida(sid)
    if sabe_conferir:
        assert est["estado"] == "enviada"
    else:
        assert est == {"estado": "falhou", "recibo": "resultado_incerto"}
        with super_cx() as cx:
            n = cx.execute("select count(*) as n from imob.alerta where empresa_id=%s and origem='saida'",
                           (empresa,)).fetchone()["n"]
        assert n == 1


def test_envio_normal_uma_vez(tmp_path, empresa):
    canal = CanalArquivo(tmp_path / "m.jsonl")
    saida.registrar_canal(canal)
    with db.empresa(empresa) as cx:
        sid = saida.agendar_envio(cx, empresa, "msg-2", "arquivo", "x", {"texto": "a"})
    assert processar_uma(["saida.enviar"]) == "feita"
    assert processar_uma(["saida.enviar"]) is None
    assert canal.envios() == ["msg-2"]
    assert _estado_saida(sid)["estado"] == "enviada"


def test_falha_certa_reenvia_sem_duplicar(tmp_path, empresa):
    """Canal recusou com certeza (NaoEnviado): volta a 'pendente' e a próxima tentativa envia uma vez."""
    base = CanalArquivo(tmp_path / "m.jsonl")

    class Instavel:
        nome = "arquivo"
        falhas = 1

        def enviar(self, destino, conteudo, chave, empresa_id=None):
            if self.falhas:
                self.falhas -= 1
                raise saida.NaoEnviado("conexão recusada")
            return base.enviar(destino, conteudo, chave)

        def ja_enviado(self, chave):
            return None

    saida.registrar_canal(Instavel())
    with db.empresa(empresa) as cx:
        sid = saida.agendar_envio(cx, empresa, "msg-3", "arquivo", "x", {"texto": "a"})
        tid = cx.execute("select id from imob.tarefa where chave='msg-3'").fetchone()["id"]
    assert processar_uma(["saida.enviar"]) == "retentar"
    assert _estado_saida(sid)["estado"] == "pendente"
    liberar_agora(tid)
    assert processar_uma(["saida.enviar"]) == "feita"
    assert base.envios() == ["msg-3"]
