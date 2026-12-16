"""Canário do guarda de rede: só roda com IMOB_CANARIO=1 (usado por scripts/motor_sem_rede.py)."""
import os
import socket

import pytest


@pytest.mark.skipif(os.environ.get("IMOB_CANARIO") != "1", reason="só no canário")
def test_canario_conexao_externa_e_bloqueada():
    s = socket.socket()
    with pytest.raises(ConnectionRefusedError, match="rede externa bloqueada"):
        s.connect(("203.0.113.7", 443))  # TEST-NET-3: nunca roteável
    s.close()
