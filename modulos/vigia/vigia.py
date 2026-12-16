"""Vigia do produto: varre tarefas travadas e prova que está vivo; vigia-do-vigia confere de fora.

- `rodar_uma_vez()`: fila_varrer() (worker morto → tarefa volta ou morre) + batimento 'vigia'.
- `conferir_vigia(limite_min)`: roda FORA do processo do vigia (timer do sistema). Se o último batimento
  passou do limite, emite alerta pelo notificador (Telegram em produção; arquivo em dev/teste).
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from typing import Callable

from modulos.nucleo import db
from modulos.nucleo.config import RAIZ


def rodar_uma_vez() -> dict:
    with db.sistema() as cx:
        r = cx.execute("select * from imob.fila_varrer()").fetchone()
        cx.execute("select imob.vigia_bater('vigia')")
    return {"recuperadas": r["recuperadas"], "mortas": r["mortas"]}


def notificar_arquivo(msg: str) -> None:
    arq = RAIZ / "var" / "alertas.log"
    arq.parent.mkdir(exist_ok=True)
    with arq.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"em": dt.datetime.now().isoformat(), "msg": msg}, ensure_ascii=False) + "\n")


def conferir_vigia(limite_min: int = 15, notificar: Callable[[str], None] = notificar_arquivo) -> bool:
    """True = vigia vivo. False = alerta emitido."""
    with db.sistema() as cx:
        ultimo = cx.execute("select imob.vigia_ultimo('vigia') as em").fetchone()["em"]
    agora = dt.datetime.now(dt.timezone.utc)
    if ultimo is None or agora - ultimo > dt.timedelta(minutes=limite_min):
        quando = ultimo.isoformat() if ultimo else "nunca"
        notificar(f"VIGIA PARADO: último batimento {quando} (limite {limite_min} min)")
        return False
    return True


if __name__ == "__main__":
    if "--conferir" in sys.argv:
        ok = conferir_vigia()
        print("vigia vivo" if ok else "alerta emitido")
        raise SystemExit(0 if ok else 1)
    print(rodar_uma_vez())
    _ = Path
