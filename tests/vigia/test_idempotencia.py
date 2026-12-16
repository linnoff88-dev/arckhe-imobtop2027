"""C2.03 (parte da fila): repetir o mesmo evento não duplica tarefa nem saída.
A parte do webhook (mesma mensagem do WhatsApp duas vezes) é testada nos canais (T2.06/T2.07)."""
from __future__ import annotations

from modulos.nucleo import db
from modulos.vigia import saida
from modulos.vigia.fila import enfileirar, processar_uma
from tests.conftest import super_cx
from tests.vigia.canal_arquivo import CanalArquivo


def test_enfileirar_repetido_mesma_tarefa(empresa):
    with db.empresa(empresa) as cx:
        a = enfileirar(cx, empresa, "teste.x", "evento-1", {"n": 1})
        b = enfileirar(cx, empresa, "teste.x", "evento-1", {"n": 2})
        n = cx.execute("select count(*) as n from imob.tarefa where tipo='teste.x'").fetchone()["n"]
    assert a == b and n == 1


def test_mesma_chave_em_empresas_diferentes_sao_tarefas_diferentes(empresa):
    import uuid
    with super_cx() as cx:
        outra = cx.execute("insert into imob.empresa(slug,nome) values (%s,'O') returning id",
                           (f"to-{uuid.uuid4().hex[:8]}",)).fetchone()["id"]
    try:
        with db.empresa(empresa) as cx:
            a = enfileirar(cx, empresa, "teste.x", "evento-9")
        with db.empresa(outra) as cx:
            b = enfileirar(cx, outra, "teste.x", "evento-9")
        assert a != b
    finally:
        with super_cx() as cx:
            cx.execute("delete from imob.tarefa where empresa_id=%s", (outra,))
            cx.execute("delete from imob.empresa where id=%s", (outra,))


def test_saida_repetida_envia_uma_vez(tmp_path, empresa):
    canal = CanalArquivo(tmp_path / "m.jsonl")
    saida.registrar_canal(canal)
    with db.empresa(empresa) as cx:
        s1 = saida.agendar_envio(cx, empresa, "resp-77", "arquivo", "x", {"texto": "a"})
        s2 = saida.agendar_envio(cx, empresa, "resp-77", "arquivo", "x", {"texto": "a"})
    assert s1 == s2
    while processar_uma(["saida.enviar"]) is not None:
        pass
    assert canal.envios() == ["resp-77"]
