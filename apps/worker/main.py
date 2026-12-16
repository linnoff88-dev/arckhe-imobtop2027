"""Worker: processa a fila (turnos do atendimento, envios, lembretes) e roda o vigia a cada minuto.
Rodar: make worker. Para parar: SIGTERM (termina a tarefa em curso)."""
from __future__ import annotations

import logging
import signal
import time

from modulos.agenda import servicos as _agenda  # noqa: F401  (registra manipulador de lembrete)
from modulos.atendimento import orquestrador as _orq  # noqa: F401  (registra turno e canal site)
from modulos.atendimento import simulado
from modulos.auditoria_comercial import regras as auditoria
from modulos.canais import registro
from modulos.nucleo import db
from modulos.vigia import vigia
from modulos.vigia.fila import nome_worker, processar_uma

logging.basicConfig(level=logging.INFO, format='{"em":"%(asctime)s","nivel":"%(levelname)s","origem":"%(name)s","msg":"%(message)s"}')
log = logging.getLogger("worker")
parar = False


def _sair(*_):
    global parar
    parar = True


def main() -> None:
    signal.signal(signal.SIGTERM, _sair)
    signal.signal(signal.SIGINT, _sair)
    registro.instalar()
    simulado.instalar()  # perfil 'simulado' disponível; o real depende da P-01
    w, ultimo_vigia = nome_worker(), 0.0
    log.info("worker %s iniciado", w)
    while not parar:
        if time.monotonic() - ultimo_vigia > 60:
            log.info("vigia: %s", vigia.rodar_uma_vez())
            if time.localtime().tm_hour >= 7:  # auditoria do dia (chave = data: uma por empresa por dia)
                auditoria.agendar_diaria()
            ultimo_vigia = time.monotonic()
        if processar_uma(worker=w) is None:
            time.sleep(0.5)
    db.fechar_pools()
    log.info("worker %s encerrado", w)


if __name__ == "__main__":
    main()
