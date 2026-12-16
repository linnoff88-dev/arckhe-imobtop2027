"""Registra os adaptadores reais de canal na saída (API e worker chamam instalar())."""
from __future__ import annotations

from modulos.vigia import saida

from .evolution import Evolution
from .telegram import Telegram
from .whatsapp_cloud import WhatsAppCloud


def instalar() -> None:
    for c in (WhatsAppCloud(), Evolution(), Telegram()):
        saida.registrar_canal(c)
