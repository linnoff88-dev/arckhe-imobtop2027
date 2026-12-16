"""C2.05: vigia parado é detectado de fora em até 15 min."""
from __future__ import annotations

from modulos.vigia import vigia
from tests.conftest import super_cx


def test_vigia_vivo_e_parado():
    avisos = []
    vigia.rodar_uma_vez()
    assert vigia.conferir_vigia(15, avisos.append) is True and avisos == []
    with super_cx() as cx:
        cx.execute("update imob.vigia_batimento set em = now() - interval '16 minutes' where nome='vigia'")
    assert vigia.conferir_vigia(15, avisos.append) is False
    assert len(avisos) == 1 and avisos[0].startswith("VIGIA PARADO")
    vigia.rodar_uma_vez()
    assert vigia.conferir_vigia(15, avisos.append) is True
